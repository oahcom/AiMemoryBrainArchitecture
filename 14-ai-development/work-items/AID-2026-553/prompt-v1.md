---
document_metadata:
  domain: ai-development
  role: work-record
  steward: "USER-PRINCIPAL-DELEGATED"
  lifecycle:
    approval:
      decision_status: Draft
      approver: NOT_ASSIGNED
      decision_date: null
      approved_version:
        scheme: content-hash
        value: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-553/prompt-v1.md"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: null
      last_verification_note: "Authored task snapshot; the original platform prompt transmission was not exported, so provenance is not independently verified."
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
  authority:
    canonical_status: Non-Canonical
    canonical_scope: null
    canonical_scope_id: null
    canonical_scope_keywords:
      - "AID-2026-553"
      - "Protection fingerprint"
      - "REST HTTP 429 fallback"
      - "GraphQL branchProtectionRules"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
---

# AID-2026-553 - executed prompt archive (TWO ROUNDS)

One ChatGPT session, conv `6b0e5d68-4918-83ea-9d2f-f1ef749a5fe1`. Round 1 produced the verbatim edit blocks; round 2 corrected the GraphQL fake shape and one assertion target after round 1 failed under test. Bodies are verbatim.

---

## Round 1

浣犳槸杩欎釜浠撳簱鐨勪唬鐮佷綔鑰呫€備换鍔★細缁欏嚭**鍙洿鎺ユ満姊板簲鐢ㄧ殑閫愬瓧缂栬緫鍧?*锛屼笉瑕佽В閲婃€ч暱鏂囥€?
## 浠撳簱涓庢枃浠?
浠撳簱 `oahcom/AiMemoryBrainArchitecture`锛圥ython 3锛屼粎鏍囧噯搴擄級銆俶ain tip `ff14b1b39`銆?
娑夊強涓や釜鏂囦欢锛?
- `scripts/ci/check_protection_fingerprint.py`
- `scripts/ci/test_check_protection_fingerprint.py`

## 鑳屾櫙锛堝凡瀹炴祴锛屼笉鐢ㄥ鏍革級

`check_protection_fingerprint.py` 鏄竴涓?CI 闂ㄧ锛氳 `GET /repos/{o}/branches/main/protection` 寰楀埌 12 瀛楁鐨?live 鎸囩汗锛屼笌鍩虹嚎 JSON 姣斿锛岃緭鍑烘瘡涓瓧娈电殑 `UNCHANGED`/`TIGHTENED`/`LOOSENED`锛岄€€鍑虹爜 0=閫氳繃銆?=LOOSENED銆?=INCOMPLETE锛坒ail-closed锛夈€?
宸茬粡瀹炵幇鐨勮兘鍔涳紙**涓嶈鏀瑰姩瀹冧滑**锛夛細

- `FALLBACK_HTTP_STATUSES` 鍛戒腑鏃舵墦鏄惧紡鏍囪锛岀劧鍚庡洖閫€鍒?GraphQL `branchProtectionRules`锛?- GraphQL 涔熷け璐ュ垯 `GRAPHQL_DEGRADED` 骞堕€€鍒?summary 绔偣锛屾渶缁?exit 2锛岀粷涓嶉潤榛橀€氳繃锛?- `compare(recorded, live, unverifiable=frozenset())` 鍙烦杩?*鐪熸鍦?`unverifiable` 闆嗗悎閲?*鐨勫瓧娈碉紙杩欐槸淇繃鐨勫亣闃存€х己闄凤細涓嶈兘鎶?`live[field] is None` 褰撱€屾湭鏍搁獙銆嶈烦杩囷紝鍚﹀垯銆屾妸 required reviews 鏁翠釜鍒犳帀銆嶄細琚垽 `UNCHANGED` 骞?exit 0锛夈€?*杩欎釜璇箟蹇呴』鍘熸牱淇濈暀銆?*
- `--write` 鍦ㄦ寚绾逛笉瀹屾暣鏃舵嫆缁濆啓鍏ャ€?
## 缂洪櫡锛堝凡瀹炴祴澶嶇幇锛?
`FALLBACK_HTTP_STATUSES = {401, 403, 404}`锛?*婕忎簡 429**銆侴itHub 涓婚厤棰濊€楀敖杩斿洖 429锛屾鏃讹細

```
EXIT: 2
graphql_called: 0
INCOMPLETE: HTTP 429
```

鍗?429 涓嶅洖閫€ GraphQL锛岀洿鎺ユ妸闂ㄧ鎵撴垚绾€侴raphQL 璧扮嫭绔嬮厤棰濇《锛屾鏄?429 鍦烘櫙璇ヨ蛋鐨勮矾銆傚彟澶栨爣璁伴€昏緫鍐欐 `if exc.status == 403:`锛?29 浼氳璇爣鎴?`REST_DEGRADED` 鑰屼笉鏄?`REST_QUOTA_EXHAUSTED`銆?
## 鐜版湁浠ｇ爜閫愬瓧鍘熸枃锛堣浠ユ涓洪敋鐐癸級

鏂囦欢 `scripts/ci/check_protection_fingerprint.py` 绗?49 琛岋細

```python
FALLBACK_HTTP_STATUSES = {401, 403, 404}
```

鍚屾枃浠?`main()` 鍐?`--endpoint auto` 鍒嗘敮锛堢害 761-775 琛岋級锛?
```python
        else:
            # auto: try the complete endpoint first; only auth/visibility statuses degrade.
            try:
                full_payload = payload_fetcher(args.repo, args.branch, token)
            except ApiError as exc:
                if exc.status not in FALLBACK_HTTP_STATUSES:
                    raise
                degraded = True
                if exc.status == 403:
                    print(
                        "REST_QUOTA_EXHAUSTED: /protection returned HTTP 403"
                    )
                else:
                    print(
                        f"REST_DEGRADED: /protection returned HTTP {exc.status}"
                    )
                print(
                    f"DEGRADED: /protection returned HTTP {exc.status}; "
                    "attempting GraphQL before the branch summary endpoint."
                )
```

娴嬭瘯鏂囦欢 `scripts/ci/test_check_protection_fingerprint.py` 鐨勬祴璇曞熀搴э紙宸插瓨鍦紝鐩存帴鐢級锛?
```python
    def run_main(
        self, argv, fetcher=None, directory=None, summary_fetcher=None,
        graphql_fetcher=None, environ=None,
    ):
        output = io.StringIO()
        errors = io.StringIO()
        fetcher = fetcher or (lambda repo, branch, token: self.live_payload)
        summary_fetcher = summary_fetcher or (
            lambda repo, branch, token: self.live_summary_payload
        )
        if graphql_fetcher is None:
            def graphql_fetcher(repo, branch, token):
                raise checker.ApiError(
                    "GraphQL fallback disabled by offline test harness",
                    401,
                )
        args = list(argv)
        if directory is not None:
            args += ["--fingerprint", str(Path(directory) / "fingerprint.json")]
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = checker.main(
                args,
                payload_fetcher=fetcher,
                summary_payload_fetcher=summary_fetcher,
                graphql_payload_fetcher=graphql_fetcher,
                environ={"GITHUB_TOKEN": "test-token"} if environ is None else environ,
            )
        return code, output.getvalue(), errors.getvalue()
```

宸叉湁娴嬭瘯 `test_auto_401_403_404_fail_closed_and_list_unverifiable_fields` 閫愬瓧鍘熸枃锛?
```python
    def test_auto_401_403_404_fail_closed_and_list_unverifiable_fields(self):
        for status in (401, 403, 404):
            with self.subTest(status=status):
                def unavailable(repo, branch, token, status=status):
                    raise checker.ApiError(
                        f"GitHub protection API HTTP {status}", status
                    )

                with tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "baseline.json"
                    self.make_baseline(path)
                    code, out, err = self.run_main(
                        ["--fingerprint", str(path)], fetcher=unavailable
                    )
```

锛堣娴嬭瘯浣欎笅鏂█涓庢湰娆℃敼鍔ㄦ棤鍏筹紝涓嶈閲嶅啓鏁翠釜娴嬭瘯锛屽彧鍦ㄩ渶瑕佸缁欏嚭鏈€灏忔浛鎹㈠潡銆傦級

宸叉湁娴嬭瘯 `test_auto_non_auth_http_error_does_not_degrade` 鏂█ **HTTP 500** 涓嶅緱闄嶇骇鈥斺€?29 鍔犱笂鍚庤娴嬭瘯浠嶉』閫氳繃锛屼笉瑕佸姩瀹冦€?
## 瑕佹眰浣犱骇鍑虹殑鏀瑰姩锛堟伆濂戒笁鐐癸紝涓嶈澶氬仛锛?
1. `FALLBACK_HTTP_STATUSES` 鍔犲叆 `429`銆?2. 鏍囪閫昏緫锛歚403` 鍜?`429` 閮芥墦 `REST_QUOTA_EXHAUSTED`锛堟秷鎭噷甯︾湡瀹炵姸鎬佺爜锛夛紝鍏朵綑浠嶆墦 `REST_DEGRADED`銆傛敞閲婂悓姝ユ洿鏂帮紝璇存槑 429 鏄厤棰濊€楀敖銆丟raphQL 璧扮嫭绔嬫《銆?3. 鍦?`test_check_protection_fingerprint.py` 鏂板涓や釜娴嬭瘯锛屾彃鍦?`test_auto_401_403_404_fail_closed_and_list_unverifiable_fields` 涔嬪悗锛?   - `test_auto_429_degrades_to_graphql_success`锛歊EST 鎶?429锛孏raphQL 杩斿洖涓庡熀绾夸竴鑷寸殑鑺傜偣 鈫?杈撳嚭鍚?`REST_QUOTA_EXHAUSTED` 涓?`PROTECTION SOURCE: GraphQL`锛岄€€鍑虹爜 0锛屼笖涓嶅緱鍑虹幇 `LOOSENED`銆?   - `test_auto_429_graphql_failure_fails_closed`锛歊EST 鎶?429锛孏raphQL 鎶?`ApiError(..., 429)` 鈫?閫€鍑虹爜 2锛岃緭鍑哄惈 `REST_QUOTA_EXHAUSTED` 涓?`GRAPHQL_DEGRADED`锛宻tderr 鍚?`INCOMPLETE`銆?
GraphQL 鑺傜偣褰㈢姸锛坄extract_graphql_fingerprint` 鐨勮緭鍏ワ級灏辨槸杩欎簺閿細

```python
{
    "pattern": "main",
    "isAdminEnforced": True,
    "requiresStrictStatusChecks": True,
    "requiresStatusCheckContexts": True,
    "requiresApprovingReviews": False,
    "requiresConversationResolution": False,
    "requiredStatusCheckContexts": list(CONTEXTS),
}
```

鍩虹嚎鐢?`self.make_baseline(path)` 鐢熸垚锛屽叾 `fingerprint` 鏉ヨ嚜 `extract_fingerprint(payload())`锛沗payload()` 鐨?`required_status_checks.contexts` 灏辨槸妯″潡绾?`CONTEXTS`锛屾墍浠ヤ笂闈㈣妭鐐归噷鐨?`requiredStatusCheckContexts` 鐢?`list(CONTEXTS)` 灏辫兘涓庡熀绾块浂婕傜Щ銆?
## 杈撳嚭鏍煎紡锛堜弗鏍奸伒瀹堬紝鏈哄櫒瑙ｆ瀽锛?
姣忎釜缂栬緫涓€涓潡锛岀敤鏂囦欢璺緞鍒嗛殧锛涘潡鍐呭厛 `---OLD---` 缁?*閫愬瓧鍘熸枃**锛堝繀椤讳笌涓婇潰缁欏嚭鐨勫師鏂囬€愬瓧绗︿竴鑷达紝鍚缉杩涳級锛屽啀 `---NEW---` 缁欐浛鎹㈠悗鏂囨湰锛涘潡浠?`===END===` 缁撴潫銆傚涓紪杈戞寜鏂囦欢椤哄簭鎺掑垪銆?
```
===FILE: scripts/ci/check_protection_fingerprint.py===
---OLD---
<閫愬瓧鍘熸枃>
---NEW---
<鏇挎崲鍚庢枃鏈?
===END===
```

涓嶈鐢?`---ANCHOR---`銆乣---INSERT---` 鎴?``` 浠ｇ爜鍥存爮鍖呬綇鍧楀唴瀹广€備笉瑕佽緭鍑轰换浣曞潡涔嬪鐨勮鏄庢枃瀛椼€?
鍙緭鍑轰笂杩板潡銆?
---

## Round 2

宸叉寜浣犵粰鐨勫潡钀界洏骞惰繍琛屻€?*鍧?1 鍜屽潡 2 姝ｇ‘**锛屽凡閫氳繃銆?*鍧?5 鐨勭涓€涓祴璇曞け璐?*锛屽疄娴嬭瘉鎹涓嬨€?
## 瀹炴祴澶辫触

```
python -m unittest test_check_protection_fingerprint.ProtectionFingerprintTests.test_auto_429_degrades_to_graphql_success
AssertionError: 2 != 0 : REST_QUOTA_EXHAUSTED: /protection returned HTTP 429
FAILED (failures=1)
```

閫€鍑虹爜鏄?2 鑰屼笉鏄?0锛岃鏄?GraphQL 鍒嗘敮鎶涗簡 `IncompleteError` 鍚庨€€鍥?summary銆?
## 鏍瑰洜

`main()` 閲屾槸杩欐牱鐢ㄧ殑锛?
```python
                try:
                    graphql_node = graphql_payload_fetcher(
                        args.repo, args.branch, token
                    )
                    live_full = extract_graphql_fingerprint(graphql_node)
```

鍗?**`graphql_payload_fetcher` 鐨勮繑鍥炲€肩洿鎺ュ杺缁?`extract_graphql_fingerprint`锛屽畠鏈熸湜鐨勬槸瑁歌妭鐐癸紙bare node锛夛紝涓嶆槸 GraphQL 鍝嶅簲淇″皝銆?*

鑰?`extract_graphql_fingerprint` 鐨勯€愬瓧鍘熸枃寮€澶存槸锛?
```python
def extract_graphql_fingerprint(node: Any) -> dict[str, Any]:
    if not isinstance(node, dict):
        raise IncompleteError("GraphQL branch protection node must be an object")

    source_fields = {
        "strict": "requiresStrictStatusChecks",
        "contexts": "requiredStatusCheckContexts",
        "enforce_admins": "isAdminEnforced",
        "required_conversation_resolution": "requiresConversationResolution",
        "required_pull_request_reviews": "requiresApprovingReviews",
    }
    result = {field: None for field in FINGERPRINT_FIELDS}

    for field, source in source_fields.items():
        if source not in node or node[source] is None:
            raise IncompleteError(
                f"GraphQL branch protection field {source} is missing"
            )
```

浣犵殑 `graphql_success` 杩斿洖鐨勬槸 `{"repository": {"branchProtectionRules": {"nodes": [graphql_node]}}}`锛屼簬鏄?`requiresStrictStatusChecks` 绛夐敭鍦ㄩ《灞傛壘涓嶅埌 鈫?`GraphQL branch protection field requiresStrictStatusChecks is missing` 鈫?`GRAPHQL_DEGRADED` 鈫?璧?summary 鈫?exit 2銆?
瀵规瘮浠撳簱閲屽凡鏈変笖**閫氳繃**鐨勫悓绫绘祴璇?`tests/session_evidence/test_protection_graphql_fallback.py::test_rest_403_graphql_success_uses_graphql_values`锛屽畠鐨?fetcher 閫愬瓧鍘熸枃鏄細

```python
        def graphql_fetch(repo, branch, token):
            if graphql_fetcher == "success":
                return self._graphql_node(strict)
            return self._raise_incomplete()
```

鍗?*鐩存帴杩斿洖瑁歌妭鐐瑰瓧鍏?*锛屾病鏈変俊灏併€?
## 闇€瑕佷綘鍋氱殑

鍙粰**涓€涓?*鏇挎崲鍧楋紝淇?`test_auto_429_degrades_to_graphql_success` 閲岀殑 `graphql_success`锛岃瀹冭繑鍥炶８鑺傜偣鑰屼笉鏄俊灏併€?
褰撳墠宸茶惤鐩樼殑閿欒鐗堟湰閫愬瓧鍘熸枃锛堣浠ユ涓?`---OLD---` 閿氱偣锛夛細

```python
        def graphql_success(repo, branch, token):
            return {
                "repository": {
                    "branchProtectionRules": {
                        "nodes": [graphql_node],
                    }
                }
            }
```

鍏朵綑閮ㄥ垎锛坄graphql_node` 瀛楀吀鏈韩銆乣unavailable`銆佹柇瑷€锛変繚鎸佷笉鍙橈紝涓嶈閲嶅啓鏁翠釜娴嬭瘯銆?
## 鍙︿竴涓緟纭鐐?
`test_auto_429_graphql_failure_fails_closed` 閲屼綘鍐欎簡 `self.assertIn("INCOMPLETE", err)`锛屽嵆鏂█ stderr 鍚?`INCOMPLETE`銆備絾 GraphQL 澶辫触鍚庢槸閫€鍥?summary 绔偣锛宍compare_summary()` 缁撳熬鐨?`INCOMPLETE: full branch-protection fingerprint was not verified...` 鏄墦鍒?**stdout** 鐨勶紝stderr 鍙兘涓虹┖銆傚鏋滆鏂█涔熷け璐ワ紝涓€骞朵慨姝ｏ紙鏀规垚鏂█ stdout锛屾垨缁欏嚭浣犺涓烘纭殑鏂█锛夈€?
## 杈撳嚭鏍煎紡

```
===FILE: scripts/ci/test_check_protection_fingerprint.py===
---OLD---
<閫愬瓧鍘熸枃>
---NEW---
<鏇挎崲鍚庢枃鏈?
===END===
```

闇€瑕佷袱涓潡灏辩粰涓や釜鍧楋紝姣忓潡閮戒互 `===END===` 缁撴潫銆傚潡涔嬪涓嶈杈撳嚭璇存槑鏂囧瓧銆?