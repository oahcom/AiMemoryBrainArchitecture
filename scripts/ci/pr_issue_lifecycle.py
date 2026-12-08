#!/usr/bin/env python3
"""PR/Issue linkage gate and idempotent release-train lifecycle synchronization."""
from __future__ import annotations
import argparse, datetime as dt, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from dataclasses import dataclass
from typing import Callable, Iterable, Mapping, Protocol, Sequence

REF_RE = re.compile(r"(?i)\b(?P<keyword>closes?|fixes?|resolves?|refs?)\s*:?[ \t]+(?P<refs>#[1-9][0-9]*(?:[ \t]*,[ \t]*#[1-9][0-9]*|[ \t]+#[1-9][0-9]*)*)")
FENCE_RE = re.compile(r"^[ \t]{0,3}(\x60{3,}|~{3,})")
FENCE_CLOSE_RE = re.compile(r"^[ \t]{0,3}(\x60{3,}|~{3,})[ \t]*$")
INLINE_RE = re.compile(r"(`+).*?\1", re.S)
EXEMPTION_LABEL = "no-issue-required"
STAGE_LABELS = {
 "linked_in_review":"issue-sync:in-review",
 "integrated_daily_branch":"issue-sync:integrated",
 "in_release_train":"issue-sync:in-train",
 "released_to_main":"issue-sync:released",
 "returned_blocked":"issue-sync:blocked",
}
STATUS_LABELS = frozenset(STAGE_LABELS.values())

class ValidationError(ValueError): pass
class GitHubAPIError(RuntimeError): pass
class ExemptedPR(Exception): pass

BLOCKQUOTE_RE = re.compile(r"^(?:[ \t]{0,3}>[ \t]?)*")

def _without_code(body: str) -> str:
    """Remove fenced, indented, and inline code from Markdown source."""
    kept=[]; fence=None; size=0; fence_quote_depth=0
    paragraph_by_depth={}; indented_code_depths=set()
    for line in body.splitlines():
        prefix=BLOCKQUOTE_RE.match(line).group(0)
        quote_depth=prefix.count(">")
        content=line[len(prefix):]
        if fence is not None and quote_depth < fence_quote_depth:
            # A blockquote fence cannot continue after leaving its container.
            fence=None; size=0; fence_quote_depth=0
        m=FENCE_RE.match(content)
        if fence is None:
            if m:
                fence=m.group(1)[0]; size=len(m.group(1)); fence_quote_depth=quote_depth
                continue
        else:
            closing=FENCE_CLOSE_RE.fullmatch(content)
            if (quote_depth >= fence_quote_depth and closing
                    and closing.group(1)[0] == fence
                    and len(closing.group(1)) >= size):
                paragraph_by_depth[fence_quote_depth]=False
                fence=None; size=0; fence_quote_depth=0
            continue

        # Track Markdown paragraph/blank state independently in each quote
        # container. Indentation uses CommonMark's four-column tab stops.
        depth=quote_depth
        is_blank=not content.strip(" \t")
        indent_columns=0
        for char in content:
            if char == " ":
                indent_columns += 1
            elif char == "\t":
                indent_columns += 4 - (indent_columns % 4)
            else:
                break
        in_indented_code=depth in indented_code_depths
        starts_indented_code=(indent_columns >= 4)
        is_atx_heading=bool(re.match(r"^[ ]{0,3}#{1,6}(?:[ \t]+|$)",content))
        is_thematic_break=bool(re.match(
            r"^[ ]{0,3}(?:(?:\*[ \t]*){3,}|(?:-[ \t]*){3,}|(?:_[ \t]*){3,})$",
            content,
        ))
        is_nonparagraph_block=is_atx_heading or is_thematic_break
        if in_indented_code:
            if is_blank:
                kept.append("")
                continue
            if starts_indented_code:
                continue
            indented_code_depths.discard(depth)
        elif starts_indented_code and not paragraph_by_depth.get(depth,False):
            indented_code_depths.add(depth)
            continue

        if is_blank or is_nonparagraph_block:
            paragraph_by_depth[depth]=False
            # A blank line or non-paragraph block ends a paragraph but does
            # not end an indented code block; that state is retained above.
        else:
            paragraph_by_depth[depth]=True
        kept.append(content if quote_depth else line)
    return INLINE_RE.sub("", "\n".join(kept))

def parse_issue_reference_details(body: str) -> tuple[tuple[int, bool], ...]:
    """Return (issue number, closing-reference) pairs, preserving first-seen order."""
    if not isinstance(body,str): raise TypeError("PR body must be text")
    details={}
    for match in REF_RE.finditer(_without_code(body)):
        is_closing = match.group("keyword").casefold() != "refs"
        for raw_number in re.findall(r"#([1-9][0-9]*)",match.group("refs")):
            number=int(raw_number)
            details[number]=details.get(number,False) or is_closing
    return tuple(details.items())

def parse_issue_references(body: str) -> tuple[int,...]:
    return tuple(number for number, _ in parse_issue_reference_details(body))

@dataclass(frozen=True)
class LinkValidation:
    valid: bool
    issue_numbers: tuple[int,...]
    exempt: bool=False
    audit: str=""

def validate_pr_issue_links(body: str, labels: Iterable[str]=(),
        resolver: Callable[[int],Mapping[str,object]|None]|None=None) -> LinkValidation:
    nums=parse_issue_references(body)
    if EXEMPTION_LABEL in {str(x).casefold() for x in labels}:
        return LinkValidation(True,nums,True,"EXEMPTED: no-issue-required label present; audit trace retained.")
    if not nums:
        raise ValidationError("PR-Issue link required: add 'Closes #123' or 'Refs #123' to the PR body, or obtain the explicit no-issue-required exemption label.")
    if resolver:
        bad=[]
        for n in nums:
            issue=resolver(n)
            if issue is None: bad.append(f"#{n} (not found)")
            elif "pull_request" in issue or issue.get("is_pull_request"): bad.append(f"#{n} (pull request, not an issue)")
            elif issue.get("state") not in ("open","closed"): bad.append(f"#{n} (invalid issue state)")
        if bad: raise ValidationError("Invalid same-repository issue reference(s): "+", ".join(bad)+". Verify each number and reference an existing Issue.")
    return LinkValidation(True,nums,False,"VALID: "+", ".join("#"+str(n) for n in nums))

class IssueClient(Protocol):
    def get_issue(self,n:int): ...
    def list_labels(self,n:int): ...
    def list_comments(self,n:int): ...
    def add_comment(self,n:int,body:str): ...
    def add_label(self,n:int,label:str): ...
    def remove_label(self,n:int,label:str): ...
    def close_issue(self,issue_number:int) -> None: ...

@dataclass(frozen=True)
class LifecycleEvent:
    pr_number:int
    issue_numbers:tuple[int,...]
    stage:str
    branch:str
    commit_sha:str
    pr_url:str
    reason:str=""
    tags:tuple[str,...]=()
    timestamp:dt.datetime|None=None
    closing_issue_numbers:tuple[int,...]=()
    def __post_init__(self):
        if self.stage not in STAGE_LABELS: raise ValueError(f"unsupported lifecycle stage: {self.stage}")
        if self.pr_number<1 or not self.issue_numbers: raise ValueError("PR number and linked issues required")
        if not re.fullmatch(r"[0-9a-fA-F]{40}",self.commit_sha): raise ValueError("commit_sha must be exactly 40 hexadecimal characters")
        if not self.branch or not self.pr_url.startswith("https://"): raise ValueError("branch and HTTPS PR URL required")

def render_status_comment(event:LifecycleEvent)->str:
    stamp=event.timestamp or dt.datetime.now(dt.timezone.utc)
    if stamp.tzinfo is None: raise ValueError("timestamp must be timezone-aware")
    stamp=stamp.astimezone(dt.timezone.utc)
    short=event.commit_sha[:12].lower()
    marker=f"<!-- aimba-issue-sync:pr={event.pr_number}:stage={event.stage}:sha={short} -->"
    return "\n".join((marker,f"### Release train status: {event.stage}",
      f"- PR: [#{event.pr_number}]({event.pr_url})",f"- Branch: `{event.branch}`",
      f"- Commit: `{event.commit_sha.lower()}`",
      f"- Updated: {stamp.isoformat(timespec='seconds').replace('+00:00','Z')}",
      f"- Reason: {event.reason.strip() or 'No additional reason supplied.'}",
      f"- Tags: {', '.join(sorted(set(event.tags))) or 'none'}"))

class LifecycleSyncEngine:
    def __init__(self,client:IssueClient): self.client=client
    def sync(self,event:LifecycleEvent)->tuple[int,...]:
        body=render_status_comment(event); marker=body.splitlines()[0]; target=STAGE_LABELS[event.stage]
        # Preflight every issue before writing to avoid a partial fan-out for invalid references.
        issue_states={}
        for n in event.issue_numbers:
            issue=self.client.get_issue(n)
            if issue is None or "pull_request" in issue or issue.get("is_pull_request"):
                raise ValidationError(f"cannot synchronize missing/non-issue #{n}")
            issue_states[n]=issue.get("state")
        for n in event.issue_numbers:
            if not any(marker in comment for comment in self.client.list_comments(n)): self.client.add_comment(n,body)
            labels=set(self.client.list_labels(n))
            for old in sorted((labels & STATUS_LABELS)-{target}): self.client.remove_label(n,old)
            if target not in labels: self.client.add_label(n,target)
            if (event.stage == "released_to_main"
                    and n in event.closing_issue_numbers
                    and issue_states[n] != "closed"):
                self.client.close_issue(n)
        return event.issue_numbers

class GitHubIssueClient:
    def __init__(self,repository:str,token:str|None=None,api_url:str="https://api.github.com"):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repository): raise ValueError("repository must be owner/name")
        self.repository=repository; self.token=token; self.api_url=api_url.rstrip("/")
    def _request(self,method,path,payload=None):
        data=json.dumps(payload).encode() if payload is not None else None
        req=urllib.request.Request(self.api_url+path,data=data,method=method,headers={
          "Accept":"application/vnd.github+json",
          "X-GitHub-Api-Version":"2022-11-28",**({"Authorization":f"Bearer {self.token}"} if self.token else {}),
          **({"Content-Type":"application/json"} if data else {})})
        try:
            with urllib.request.urlopen(req,timeout=20) as r:
                raw=r.read(); return json.loads(raw) if raw else None
        except (urllib.error.URLError,urllib.error.HTTPError,TimeoutError) as e:
            raise GitHubAPIError(f"GitHub API {method} {path} failed: {e}") from e
    def get_issue(self,n):
        try: return self._request("GET",f"/repos/{self.repository}/issues/{n}")
        except GitHubAPIError as exc:
            if "HTTP Error 404" in str(exc): return None
            raise
    def _all_pages(self,path):
        items=[]; page=1
        while True:
            batch=self._request("GET",f"{path}?per_page=100&page={page}")
            if not isinstance(batch,list): raise GitHubAPIError(f"GitHub API returned a non-list for {path}")
            items.extend(batch)
            if len(batch)<100: return items
            page+=1
    def list_labels(self,n): return [x["name"] for x in self._all_pages(f"/repos/{self.repository}/issues/{n}/labels")]
    def list_comments(self,n): return [x.get("body","") for x in self._all_pages(f"/repos/{self.repository}/issues/{n}/comments")]
    def add_comment(self,n,body): self._request("POST",f"/repos/{self.repository}/issues/{n}/comments",{"body":body})
    def add_label(self,n,label):
        encoded=urllib.parse.quote(label,safe="")
        try: self._request("GET",f"/repos/{self.repository}/labels/{encoded}")
        except GitHubAPIError as exc:
            if "HTTP Error 404" not in str(exc): raise
            self._request("POST",f"/repos/{self.repository}/labels",{
              "name":label,"color":"ededed","description":"Managed by the PR-Issue lifecycle automation"})
        self._request("POST",f"/repos/{self.repository}/issues/{n}/labels",{"labels":[label]})
    def close_issue(self,issue_number:int) -> None:
        self._request("PATCH",f"/repos/{self.repository}/issues/{issue_number}",{"state":"closed"})
    def get_pull_request(self,n): return self._request("GET",f"/repos/{self.repository}/pulls/{n}")
    def pulls_for_commit(self,sha): return self._request("GET",f"/repos/{self.repository}/commits/{sha}/pulls?per_page=100")
    def remove_label(self,n,label):
        try: self._request("DELETE",f"/repos/{self.repository}/issues/{n}/labels/{urllib.parse.quote(label,safe='')}")
        except GitHubAPIError as e:
            if "HTTP Error 404" not in str(e): raise

def _is_pr_merged(pr:Mapping[str,object])->bool:
    if "merged" in pr:
        return bool(pr.get("merged"))
    return bool(pr.get("merged_at"))

def _validate_explicit_stage(stage:str,pr:Mapping[str,object],base:str,verified_push_branch:str|None=None)->None:
    merged=_is_pr_merged(pr)
    if stage=="released_to_main":
        if not merged:
            raise ValidationError("released_to_main requires a merged pull request")
        if verified_push_branch=="main":
            if base!="main" and not base.startswith("release/"):
                raise ValidationError(f"released_to_main requires base 'main' or 'release/*' on main push, got {base!r}")
        elif base!="main":
            raise ValidationError(f"released_to_main requires base branch 'main', got {base!r}")
    elif stage=="integrated_daily_branch":
        if not merged:
            raise ValidationError("integrated_daily_branch requires a merged pull request")
        if not base.startswith("release/"):
            raise ValidationError(f"integrated_daily_branch requires a 'release/*' base branch, got {base!r}")
        if verified_push_branch and base!=verified_push_branch:
            raise ValidationError(f"integrated_daily_branch base {base!r} does not match pushed branch {verified_push_branch!r}")

def event_from_payload(payload:Mapping[str,object],stage:str|None=None,reason:str="",
        resolver:Callable[[int],Mapping[str,object]|None]|None=None,
        verified_push_branch:str|None=None)->LifecycleEvent:
    pr=payload.get("pull_request") or {}
    if not pr: raise ValidationError("event does not contain pull_request context")
    labels=[x.get("name","") for x in (pr.get("labels") or [])]
    body=str(pr.get("body") or "")
    checked=validate_pr_issue_links(body,labels,resolver=resolver)
    if checked.exempt: raise ExemptedPR(checked.audit)
    reference_details=parse_issue_reference_details(body)
    closing_issue_numbers=tuple(number for number,is_closing in reference_details if is_closing)
    action=str(payload.get("action","")); base=str((pr.get("base") or {}).get("ref",""))
    merged=_is_pr_merged(pr)
    if stage is None:
        if action=="closed" and merged and base=="main": stage="released_to_main"
        elif action=="closed" and merged and base.startswith("release/"): stage="integrated_daily_branch"
        elif any(x in labels for x in ("owner-blocked","release-blocked")): stage="returned_blocked"
        elif "release-train" in labels: stage="in_release_train"
        elif action=="closed" and not merged: stage="returned_blocked"
        else: stage="linked_in_review"
    else:
        _validate_explicit_stage(stage,pr,base,verified_push_branch=verified_push_branch)
    head=pr.get("head") or {}
    return LifecycleEvent(int(pr["number"]),checked.issue_numbers,stage,str(head.get("ref","unknown")),
      str(head.get("sha","")),str(pr.get("html_url","")),reason or f"GitHub pull_request action: {action or 'workflow_dispatch'}",
      tuple(labels),closing_issue_numbers=closing_issue_numbers)

def main(argv:Sequence[str]|None=None)->int:
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--event-path",default=os.environ.get("GITHUB_EVENT_PATH"))
    p.add_argument("--stage",choices=tuple(STAGE_LABELS)); p.add_argument("--pr-number",type=int)
    p.add_argument("--reason",default=os.environ.get("LIFECYCLE_REASON",""))
    p.add_argument("--validate-only",action="store_true"); p.add_argument("--repo","--repository",dest="repository",default=os.environ.get("GITHUB_REPOSITORY",""))
    a=p.parse_args(argv)
    try:
        if not a.event_path: raise ValidationError("GITHUB_EVENT_PATH/--event-path required")
        with open(a.event_path,encoding="utf-8") as f: payload=json.load(f)
        if a.validate_only:
            resolver=(GitHubIssueClient(a.repository,token=None).get_issue
                      if a.repository else None)
            event=event_from_payload(payload,a.stage,a.reason,resolver=resolver)
            print("PR-Issue validation passed: "+", ".join("#"+str(n) for n in event.issue_numbers)); return 0
        token=os.environ.get("GITHUB_TOKEN")
        if not token or not a.repository: raise ValidationError("GITHUB_TOKEN and GITHUB_REPOSITORY required")
        client=GitHubIssueClient(a.repository,token)
        if not payload.get("pull_request") and a.pr_number:
            payload={"action":"workflow_dispatch","pull_request":client.get_pull_request(a.pr_number)}
        pushed_ref=str(payload.get("ref",""))
        event_name=os.environ.get("GITHUB_EVENT_NAME","")
        is_pull_request_event=event_name in ("pull_request","pull_request_target")
        is_push_event = event_name == "push" or (not is_pull_request_event and "commits" in payload)
        if is_push_event and pushed_ref.startswith("refs/heads/"):
            branch=pushed_ref.removeprefix("refs/heads/")
            if branch == "main":
                push_stage="released_to_main"
            elif branch.startswith("release/"):
                push_stage="integrated_daily_branch"
            else:
                raise ValidationError(f"lifecycle sync is not enabled for pushed branch {branch!r}")
            commit_ids=[str(item.get("id","")) for item in (payload.get("commits") or [])]
            commit_ids.append(str((payload.get("head_commit") or {}).get("id") or payload.get("after") or ""))
            pushed_commits={sha.lower() for sha in commit_ids if re.fullmatch(r"[0-9a-fA-F]{40}",sha)}
            prs_by_number={}
            for sha in dict.fromkeys(c.lower() for c in commit_ids if re.fullmatch(r"[0-9a-fA-F]{40}",c)):
                for pr in client.pulls_for_commit(sha):
                    if not _is_pr_merged(pr):
                        continue
                    pr_base=str((pr.get("base") or {}).get("ref",""))
                    if branch=="main":
                        if pr_base!="main" and not pr_base.startswith("release/"):
                            continue
                    elif pr_base!=branch:
                        continue
                    merge_sha=str(pr.get("merge_commit_sha") or "").lower()
                    head_sha=str((pr.get("head") or {}).get("sha") or "").lower()
                    if merge_sha:
                        if merge_sha not in pushed_commits:
                            continue
                    elif head_sha not in pushed_commits:
                        continue
                    prs_by_number[int(pr["number"])]=pr
            if not prs_by_number:
                raise ValidationError(f"no qualifying merged PR found for {branch} push commits")
            updated=[]
            for pr in prs_by_number.values():
                lifecycle_event=event_from_payload({"action":"closed","pull_request":pr},push_stage,
                    a.reason or f"Promoted to {branch}",verified_push_branch=branch)
                for n in lifecycle_event.issue_numbers:
                    issue=client.get_issue(n)
                    if issue is None or "pull_request" in issue or issue.get("state") not in ("open","closed"):
                        raise ValidationError(f"invalid same-repository Issue #{n}")
                updated.extend(LifecycleSyncEngine(client).sync(lifecycle_event))
            print(f"{push_stage} synchronized to {len(set(updated))} Issue(s)."); return 0
        event=event_from_payload(payload,a.stage,a.reason)
        for n in event.issue_numbers:
            issue=client.get_issue(n)
            if issue is None or "pull_request" in issue or issue.get("state") not in ("open","closed"):
                raise ValidationError(f"invalid same-repository Issue #{n}")
        updated=LifecycleSyncEngine(client).sync(event)
        print(f"Lifecycle stage {event.stage} synchronized to {len(updated)} issue(s)."); return 0
    except ExemptedPR as e:
        print(str(e)); return 0
    except (OSError,ValueError,KeyError,TypeError,GitHubAPIError) as e:
        print(f"::error::{e}",file=sys.stderr); return 1

if __name__=="__main__": raise SystemExit(main())
