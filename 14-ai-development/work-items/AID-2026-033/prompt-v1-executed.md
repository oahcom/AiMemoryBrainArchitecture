---
document_metadata:
  domain: ai-development
  role: work-record
  lifecycle:
    approval:
      decision_status: Draft
      approver: null
      decision_date: null
      approved_version: null
      approval_scope:
        type: Full-document
      approval_applicability: Not-Applicable-To-Current-Version
      evidence_reference:
        - "14-ai-development/work-items/AID-2026-033/manifest.yaml"
        - "#1576"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-11-28"
      last_verification_note: "本文件声明为实际发送字节快照，记录的 213778 字节及 SHA-256 来自已提供的本地测量值；发送内容的独立来源验证仍为 NOT_VERIFIED，且不证明 CI、评审或验收状态。"
    usage_status: Active
    modification_status: Modified
    supersession:
      supersedes: []
      supersession_reason: null
      effective_date: null
    archival:
      archived_date: null
      archival_reason: null
      archival_reference: null
  authority:
    canonical_status: Non-Canonical
    canonical_scope: "本文件记录 AID-2026-033 实施会话实际发送的提示词字节快照及其大小、摘要和来源验证状态。"
    canonical_scope_id: "ai-development/aid-2026-033-executed-prompt-byte-snapshot"
    canonical_scope_keywords:
      - "AID-2026-033"
      - "executed-prompt"
      - "byte-snapshot"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---

# AID-2026-033 — Executed Prompt Snapshot

This file is the byte concatenation of every prompt sent to the implementing ChatGPT session
for this work item, in send order. Each round is delimited by an HTML comment naming the
prompt file. The SHA-256 and byte count of this file are recorded in the manifest and in
session-evidence.md.

<!-- round 1 : N25-differential-AID-2026-033.md -->

# 浠诲姟锛氭妸 required 闂ㄧ浠庛€岀粷瀵瑰垽瀹氥€嶆敼鎴愩€岀浉瀵?base 鐨勫樊鍒嗗垽瀹氥€嶏紙AID-2026-033锛?
浣犳槸鏈粨搴撶殑鍞竴浣滆€呫€備互涓嬩簨瀹炲叏閮ㄦ湰杞疄娴嬨€備唬鐮併€乊AML銆佹祴璇曘€乵anifest銆丳R 鏍囬涓庢鏂囧叏閮ㄧ敱浣犱骇鍑猴紱鎴戝彧鍋氭満姊拌惤鐩樹笌楠岃瘉銆?
**鎴戝厛鍓嶇殑涓€涓垽鏂凡琚瘉鎹帹缈伙紝璇蜂笉瑕佹部鐢?*锛氭垜鍘熸湰鎯炽€屾妸 base 娴嬮噺闄嶇骇涓鸿鍛娿€嶃€傝繖涓嶆垚绔嬧€斺€斿喕缁撴湡闂?`candidate_status` **鍚屾牱鏄?2**锛屽洜涓哄€欓€夋爲 = base + PR 鏀瑰姩锛宐ase 閲岀殑鍧忛敋鐐逛篃鍦ㄥ€欓€夋爲閲屻€傚彧闄嶇骇 base 娴嬮噺锛宑andidate 浠嶇劧绾紝浠€涔堜篃瑙ｄ笉寮€銆?
---

## 浜嬫晠锛氬叏浠撳悎骞跺喕缁?2 灏忔椂 35 鍒嗛挓

| 鏃堕棿锛?0800锛?| 浜嬪疄 |
|---|---|
| 12:51:56 | `2ab66153`锛?1512锛夊紩鍏?`scripts/ci/manifest-pin-ledger.md`锛宐lob-pin 棣栨绾?|
| 12:53:13 | main 鏈€鍚庝竴娆℃帹杩?`f0843a8f`锛屾鍚庡仠婊?|
| 12:53 鈫?15:28 | **22 娆?workflow run 杩炵孩锛? 缁?*锛?0 涓?open PR 涓?19 涓崱鍦ㄥ悓涓€涓?step |
| 15:28:11 | #1543锛堝彧鏀?ledger 涓よ閿氱偣锛?4/鈭?锛夊悎骞讹紝**瀹冭嚜宸辨槸绾㈢殑**锛岄潬 `enforce_admins=false` 寮鸿鍚堝叆 |
| 15:28:19 | main push `0194920a` 杞豢锛屽喕缁撹В闄?|

澶辫触 step锛歚Repository hygiene (hard gate)` 鈫?`Measure manifest blob-pin baseline and negative sample`銆?
### 澶辫触鍘熸枃

```
main=f0843a8f38a420883921cfda96b515204967f885 manifests=167 pins=296 ok=294 mismatch=0 path_missing=2 incomplete=1 unbound=0
PATH_MISSING path=14-ai-development/work-items/AID-2026-261/prompt-v1.md; declared=0000000000000000000000000000000000000000000000000000000000000000
INCOMPLETE ledger=scripts/ci/manifest-pin-ledger.md: ledger repin commit 6045af65fcc2e89d1895e09ed666af4d737203bf is not an ancestor of target f0843a8f38a420883921cfda96b515204967f885
##[error]Process completed with exit code 2.
```

### 鏈哄埗

`6045af65` 鏄 squash 鎺夌殑鍘嗗彶锛屽唴瀹硅繘浜?main锛屼絾鎻愪氦鏈韩涓嶆槸 main 鐨勭鍏堛€俵edger 鐨勯敋鐐规牎楠岋紙瑙勫垯 4锛歚repin_commit` 蹇呴』鏄楠岃瘉鎻愪氦鐨勭鍏堬級鍥犳姘镐箙澶辫触銆?
璇?step 璺戜笁娆℃祴閲忥細

```yaml
set +e
python3 scripts/ci/check_manifest_blob_pins.py --commit "$BASE_SHA" --allow-missing-ledger   # base_status
python3 scripts/ci/assert_manifest_blob_pin_negative.py --commit 9a2063ae...                # negative_status
python3 scripts/ci/check_manifest_blob_pins.py --commit "$GITHUB_SHA"                        # candidate_status
set -e
if [ "$base_status" -gt 1 ] || [ "$negative_status" -gt 1 ] || [ "$candidate_status" -gt 1 ]; then
  echo "INCOMPLETE: at least one requested scan could not be completed"; exit 2
fi
```

- `--allow-missing-ledger` 鍙鐩栥€宭edger 涓嶅瓨鍦ㄣ€嶏紝涓嶈鐩栥€宭edger 瀛樺湪浣嗛敋鐐归潪绁栧厛銆嶃€傚疄娴嬩袱绉嶈皟鐢ㄩ兘 exit 2锛?
```
python scripts/ci/check_manifest_blob_pins.py --commit f0843a8f                        鈫?2
python scripts/ci/check_manifest_blob_pins.py --commit f0843a8f --allow-missing-ledger 鈫?2
```

- **base 鍧?鈫?鍊欓€夋爲涔熷潖 鈫?姣忎釜 PR 閮界孩 鈫?鑰屽敮涓€鑳戒慨 base 鐨勫姩浣滄槸鍚堝苟 鈫?鍚堝苟琚繖涓孩鎸′綇銆?* 杩欐槸涓€涓棴鍚堟閿侊紝瀹炴祴 155 鍒嗛挓銆?- 瀹為檯鐨勮В鍐绘墜娈垫槸**鍏虫帀 `enforce_admins`**锛?5:28 鏃惰鍊间负 false锛岀幇宸叉仮澶嶄负 true锛夈€備篃灏辨槸璇达細**姝婚攣鏈€缁堟槸鐢ㄣ€屽叧鎺変繚鎶ゃ€嶈В鍐崇殑锛屼笉鏄敤銆屼慨濂介棬绂併€嶈В鍐崇殑銆?* 杩欐槸鏈粨搴撶洰鍓嶆渶涓ラ噸鐨勬不鐞嗙己闄封€斺€旈棬绂佹妸涓€涓叏灞€涓嶅彉閲忕殑杩濅緥鍙樻垚浜嗐€屽繀椤荤粫杩囦繚鎶ゆ墠鑳戒慨銆嶃€?
## 宸叉湁瑁佸喅锛堜笉寰楁帹缈伙紝鍙兘瀹炵幇锛?
涓婁竴杞姇閫掔粰浣犵殑闂銆屾亽绾㈡槸鏀归敋鐐硅繕鏄敼鎴愬彧鏌ュ閲忋€嶏紝浣犵殑鍥炵瓟鏄細

> 鏀归敋鐐光€斺€旀湰妗?ledger 楠岃瘉鐨勬槸銆屽叏灞€ pin 瀹屾暣鎬т笉鍙橀噺銆嶏紝涓嶆槸澧為噺绾︽潫锛涙敼鎴愬彧鏌?base 涔嬪悗鏂板鐨?pin 浼氳鏃㈡湁澶辨晥閿氱偣姘镐箙閫冩锛屽睘浜庨檷绾ч棬绂佽涔夎€岄潪淇鏁版嵁銆?
鎵€浠ワ細**涓嶅彉閲忔湰韬繚鐣欙紝閿氱偣淇鐓у仛**锛堝凡鐢?#1543 瀹屾垚锛夈€傛湰浠诲姟瑙ｅ喅鐨勬槸**鍙︿竴涓棶棰?*锛氬綋涓嶅彉閲忓湪 base 涓婂凡缁忚繚渚嬫椂锛岄棬绂佷笉璇ユ妸銆屼慨瀹冪殑閭ｄ釜 PR銆嶄篃涓€璧锋尅浣忋€?
## 鐩爣锛氬樊鍒嗗垽瀹?
鍒ゆ嵁锛堝浠讳綍銆屽叏灞€涓嶅彉閲忋€嶅瀷妫€鏌ラ兘鎴愮珛锛夛細

```
V(ref)  = 鍦ㄨ ref 鐨勬爲涓婃祴鍑虹殑杩濅緥闆嗗悎
new     = V(candidate) 鈭?V(base)
verdict = PASS  鑻?new 涓虹┖
        = FAIL  鑻?new 闈炵┖锛岄€愭潯鎵撳嵃 NEW:
        = 2     鑻?base 涓嶅彲瑙ｆ瀽/涓嶅彲娴嬶紙鏃犳硶姣旇緝锛宖ail closed锛?```

鎬ц川锛堣纭鎴栧弽椹筹紝鍚勪竴涓ゅ彞锛夛細

1. **淇笉鍙橀噺鐨勪汉鑳借繘**锛歝andidate 淇帀涓€鏉?鈫?`new` 涓虹┖ 鈫?缁裤€傛閿佹秷澶便€?2. **涓嶄慨鐨勪汉涔熻兘杩?*锛歜ase 鐨勫瓨閲忚繚渚嬩笉绠楀湪浠讳綍 PR 澶翠笂銆傝繖姝ｆ槸銆屼笉鍙橀噺褰掍富骞层€佸閲忓綊 PR銆嶃€?3. **涓嶄細璁╀笉鍙橀噺鑵愮儌**锛氬洜涓?base 鑷韩浠嶇敱 `push: main` + 瀹氭椂浠诲姟鐙珛娴嬶紝涓旇娴嬫硶**涓嶈繘 required**銆佸彧鍙戣鍛娿€?4. **涓嶈兘闈犲垹鍩虹嚎閲嶇疆**锛歭edger/鍩虹嚎鏂囦欢鏈韩鍙椼€屽€欓€夌浉瀵?base 鍙澶氫笉璁稿皯銆嶇害鏉燂紙`gate_ratchet.py` 宸叉湁杩欎竴灞傦紝鍒牬鍧忥級銆?
---

## 浜や粯鐗?
### 1. `===DECISION===`

鍥炵瓟锛?
1. 涓婅堪宸垎鍒ゆ嵁鏈夋病鏈夊弽渚嬶紵锛堜緥濡傦細鏌愮被杩濅緥蹇呴』缁濆鍒ゅ畾锛屽樊鍒嗕細璁╁畠鏃犻檺绱Н锛夊鏋滄湁锛屾寚鍑哄摢浜涙鏌ュ繀椤讳繚鎸佺粷瀵癸紝骞剁粰鍑哄垽鎹€?2. 宸垎涓?`gate_ratchet.py` 鐜版湁銆宑andidate 鈯?base baseline銆嶇殑鍏崇郴锛氭槸閲嶅銆佹槸鏇夸唬銆佽繕鏄垎灞傦紵缁欏嚭缁撹锛屼笉瑕佹ā妫变袱鍙€?3. 宸垎妯″紡涓嬶紝`V(ref)` 鐨勬瘮杈冮敭鏄粈涔堬紵锛堝繀椤昏兘鍖哄垎銆屽悓涓€鏉¤繚渚嬫崲浜嗚鍙枫€嶄笌銆屾柊澧炰竴鏉¤繚渚嬨€嶏紱缁欏嚭閿殑鏋勬垚锛?
### 2. 瀹炵幇锛氫竴涓彲澶嶇敤鐨勫樊鍒嗗師璇?+ 鎺ュ叆 blob-pin

纭害鏉燂細

- 宸垎璇箟鍋氭垚**涓€涓叡浜師璇?*锛堝嚱鏁版垨灏忔ā鍧楋級锛屼笉瑕佸湪姣忎釜妫€鏌ュ櫒閲屽悇鍐欎竴閬嶃€傚畠鏄湰浠诲姟鐨勬牳蹇冧骇鍑猴紝鍚庣画 `check_session_identity.py`锛堝伐浣滈」 AID-2026-032锛変細鐩存帴澶嶇敤銆傜粰鍑哄師璇殑璺緞銆佺鍚嶃€侀€€鍑虹爜璇箟銆?- `check_manifest_blob_pins.py` 鏂板 `--diff-base REF`銆備笌 `--commit` 鐨勫叧绯伙細`--diff-base` 鏃?`--commit` 鏄?candidate銆?- `--diff-base` 涓?`--ledger` / `--allow-missing-ledger` 鐨勪氦浜掑繀椤绘槑纭畾涔夈€?- 璐熸牱鏈?`assert_manifest_blob_pin_negative.py --commit 9a2063ae...` **淇濇寔缁濆鍒ゅ畾**锛堝畠楠岃瘉鐨勬槸銆岃繖涓笉鍙彉鎻愪氦蹇呴』琚嫆缁濄€嶏紝涓?base 鏃犲叧锛夛紝涓嶅緱鏀规垚宸垎銆?- **job 鐨?`name:` 蹇呴』淇濇寔 `Repository hygiene (hard gate)`**锛屼笉寰楁柊澧?required context锛屼笉寰楁柊澧?workflow 鏂囦欢銆?- 鐜版湁琛屼负涓嶅緱鍥炲綊锛氬湪 `origin/main`锛坄0194920a` 涔嬪悗锛変笂璺?`--commit origin/main` 蹇呴』浠嶇劧 exit 0銆?
### 3. 淇敼 `.github/workflows/repository-hygiene.yml`

- step 6锛歜ase 娴嬮噺鏀逛负**闈炶嚧鍛界殑鍙娴嬮€氶亾**锛坄::warning::` + `$GITHUB_STEP_SUMMARY`锛屽啓鏄庡叿浣撳師鍥犱笌 ref锛夛紝涓嶅啀鍙備笌 `exit 2`銆?- step 6锛歝andidate 娴嬮噺鏀圭敤 `--diff-base "$BASE_SHA"`銆?- step 7锛圧atchet manifest blob pins锛変繚鎸佺幇鐘讹紝闄ら潪浣犺璇佸繀椤绘敼銆?- `set -euo pipefail` 杈圭晫涓嶅緱鏀瑰潖锛沗candidate` 涓?2锛堜笉鍙祴锛夋椂浠嶅繀椤?fail closed銆?
`===EDIT===` 鏍煎紡锛團IND 蹇呴』鍦ㄦ枃浠朵腑鍞竴锛夛細

```
===EDIT===
FILE: .github/workflows/repository-hygiene.yml
FIND:
<鍘熸枃锛屽惈瓒冲涓婁笅鏂囦繚璇佸敮涓€>
NEW:
<鏇挎崲鍚?
===END===
```

### 4. 娴嬭瘯 鈮? 涓?+ 鍙樺紓 2 椤?
瑕嗙洊锛氬樊鍒嗙┖銆佸樊鍒嗛潪绌恒€乥ase 涓嶅彲瑙ｆ瀽銆乧andidate 涓嶅彲瑙ｆ瀽銆乥ase 鍚繚渚嬭€?candidate 淇帀锛堝繀椤荤豢锛夈€乧andidate 鏂板涓€鏉★紙蹇呴』绾級銆佸悓涓€杩濅緥鎹㈣鍙凤紙蹇呴』缁匡紝璇佹槑姣旇緝閿纭級銆佽礋鏍锋湰浠嶇粷瀵瑰垽瀹氥€乣origin/main` 涓嶅洖褰掋€?
鍙樺紓锛歁1 璁╁樊鍒嗘妸 base 鐨勮繚渚嬩篃绠楄繘鏉ワ紙蹇呴』鏈夋祴璇曠孩锛夛紱M2 璁╁樊鍒嗗拷鐣?candidate 鐨勬柊澧烇紙蹇呴』鏈夋祴璇曠孩锛夈€傝褰曠孩娴嬭瘯鍚嶏紝瀹屽叏杩樺師鍚庡璺戝叏缁裤€?
### 5. 鏈湴澶嶇幇鍒ゆ嵁

缁欏嚭鍙洿鎺ヨ繍琛岀殑鍛戒护锛岃瘉鏄庯細

- (a) 鍦?`f0843a8f`锛堝潖 base锛変笂锛宍--diff-base` 鐩稿 `0194920a`锛堝凡淇級鈫?鍥犱负鍊欓€夋洿宸紝蹇呴』绾紱
- (b) 鍦?`0194920a`锛堝凡淇級涓婏紝`--diff-base 0194920a` 鈫?0 澧為噺锛岀豢锛?- (c) 鍦?`f0843a8f` 涓婏紝`--diff-base f0843a8f` 鈫?0 澧為噺锛岀豢锛?*杩欏氨鏄綋鏃跺簲璇ユ斁琛?#1543 鐨勫垽瀹?*锛夈€?
(c) 鏄湰浠诲姟鐨勯獙鏀舵牳蹇冿細**褰撴椂 #1543 鐨勬爲鐩稿瀹冭嚜宸辩殑 base 骞舵病鏈夋柊澧炶繚渚嬶紝瀹冨簲璇ョ豢銆?*

### 6. `AID-2026-033` 瀹屾暣娉ㄥ唽鏉愭枡

缂栧彿宸叉牳楠岋細`git grep -h -o -E 'AID-2026-033' origin/main` 闆跺懡涓€?
鐢?`===FILE===` 鍧楃粰鍑哄叏鏂囷細

- `14-ai-development/work-items/AID-2026-033/manifest.yaml`
  - `implementing_ai_session`锛氬崟鍊硷紝鍗犱綅 `{{CONV_ID}}`锛堜笉瑕佺紪閫?UUID锛?  - `session_identity_status: RECORDED`
  - `executed_prompt_snapshot_file`锛氬叏璺緞鎸囧悜鏈伐浣滈」 `prompt-v1.md`
  - `executed_prompt_bytes`锛氭暣鏁帮紝鍗犱綅 `{{PROMPT_BYTES}}`
  - 璇ユ枃浠?sha256锛氬崰浣?`{{PROMPT_SHA256}}`锛?4 hex锛?  - `lifecycle` / `steward` / `role` / `evidence_verification` / `base_commit_sha`锛堝崰浣?`{{BASE_SHA}}`锛? `tracking_issue`锛堥』鍙В鏋愶紱鑻ラ渶鏂板缓 Issue锛岀粰鍑烘爣棰?姝ｆ枃锛屾垜鐢?REST 寤猴級
- `evidence.md`锛堜簨鏁呮椂闂寸嚎銆?2 娆¤繛绾€佸け璐ュ師鏂囥€佹満鍒躲€佸樊鍒嗗垽鎹€佷笁鎯呭舰楠屾敹銆佷负浠€涔堜笉鏄斁瀹斤級
- `session-evidence.md`锛坄## Actual AI input` 闈炵┖锛屽惈鍗犱綅 `{{SEND_LINE}}`锛?- `prompt-v1.md`锛堝崰浣嶏紝鎴戣惤鐪熷疄鏂囦欢锛?- `INDEX.md` 涓€琛岋紙9 鍒楋紝鐘舵€?`DRAFT`锛?
### 7. `===PR===`

- 鏍囬锛歚fix(ci): judge a pull request against its base instead of absolutely (AID-2026-033)`
- 姝ｆ枃蹇呴』鍚細155 鍒嗛挓鏃堕棿绾裤€?2 娆¤繛绾€佸け璐ュ師鏂囥€乣--allow-missing-ledger` 涓嶈鐩栭潪绁栧厛鐨勫疄娴嬨€佹閿侀棴鐜€?*銆岃В鍐婚潬鍏虫帀 enforce_admins銆?*杩欎竴鐐广€佸樊鍒嗗垽鎹笌涓夋儏褰㈤獙鏀躲€佸綊灞炶鏄庯紙鍙敼涓€涓?required job 鐨勪袱涓?step锛屼笉鏀逛粬浜哄伐浣滈」锛屼笉鏂板 context锛夈€佷互鍙娿€屼负浠€涔堣繖涓嶆槸鏀惧銆嶏紙璐熸牱鏈粛缁濆锛沚ase 杩濅緥浠嶇敱 push/cron 鐩戣锛涘€欓€夌浉瀵?base 鍙澶氫笉璁稿皯锛夈€?
---

## 涓婁笅鏂囷紙鐪熷疄鏂囦欢鍐呭锛?
## MAIN
origin/main = 5fc2acb460d2c96d0a600b55866255ec43e998b6

## .github/workflows/repository-hygiene.yml (job header + the fatal step + neighbours)
```yaml
name: Repository hygiene

concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.head.sha || github.sha }}
  cancel-in-progress: true

on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
  # `Repository hygiene (hard gate)` is required; the queue only reports checks
  # produced by `merge_group`.
  merge_group:
    types: [checks_requested]
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  repository-hygiene:
    name: Repository hygiene (hard gate)
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Self-check the gate
        run: python3 scripts/test_check_repository_hygiene.py

      # One invocation, not two. This job used to run the script here with no
      # --base/--head and again below with them. The first run silently skipped
      # new-file admission and printed the same line a full run prints, so the
      # step name claimed a check it had not performed; deleting the second
      # step would have left the gate green with admission gone (#1212). The
      # script now refuses an unqualified run (exit 2, SKIPPED), and the range
      # is supplied here, where the head-tree checks and new-file admission
      # then run together in this one step.
      - name: Check committed repository hygiene and new-file admission
        env:
          # merge_group: the range is the queue candidate against the queue
          # base; pull_request: the PR head against its base; push: event.before.
          BASE_SHA: ${{ github.event_name == 'merge_group' && github.event.merge_group.base_sha || github.event_name == 'pull_request' && github.event.pull_request.base.sha || github.event.before }}
          HEAD_SHA: ${{ github.event_name == 'merge_group' && github.event.merge_group.head_sha || github.event_name == 'pull_request' && github.event.pull_request.head.sha || github.sha }}
        run: |
          python3 scripts/ci/check_repository_hygiene.py \
            --base "$BASE_SHA" \
            --head "$HEAD_SHA"

      # Every committed manifest, not the one AID-2026-001 names. The other
      # strict-parse job hard-codes a single path in both its `paths:` filter
      # and its body, so the rest were parsed by nothing. This step carries no
      # `paths:` filter of its own: the job around it runs on every pull
      # request, which is the point (AID-2026-078 AC4). The gate's self-check
      # runs first, for the same reason the other gates in this file do.
      - name: Check every work-item manifest parses
        shell: bash
        run: |
          set -euo pipefail
          python3 -c "import yaml" || python3 -m pip install --quiet --disable-pip-version-check PyYAML==6.0.2
          (cd scripts/ci && python3 -m unittest test_check_manifest_parse)
          python3 scripts/ci/check_manifest_parse.py

      - name: Measure manifest blob-pin baseline and negative sample
        env:
          GITHUB_EVENT_BEFORE: ${{ github.event.before || '' }}
          GITHUB_EVENT_MERGE_GROUP_BASE_SHA: ${{ github.event.merge_group.base_sha || '' }}
        shell: bash
        run: |
          set -euo pipefail
          BASE_SHA="$(python3 scripts/ci/resolve_manifest_blob_pin_base.py)"
          echo "Resolved merge-candidate base: $BASE_SHA"

          set +e

          # Historical base may predate the ledger. This exception is
          # deliberately scoped to this base-only measurement.
          python3 scripts/ci/check_manifest_blob_pins.py \
            --commit "$BASE_SHA" \
            --allow-missing-ledger
          base_status=$?

          # The immutable negative sample remains under the strict default.
          python3 scripts/ci/assert_manifest_blob_pin_negative.py \
            --commit 9a2063ae1fa5d905b3817cd4eddba065a06daa73
          negative_status=$?

          # Candidate verification must remain strict: missing ledger is INCOMPLETE.
          python3 scripts/ci/check_manifest_blob_pins.py \
            --commit "$GITHUB_SHA"
          candidate_status=$?
          set -e

          if [ "$base_status" -gt 1 ] || \
             [ "$negative_status" -gt 1 ] || \
             [ "$candidate_status" -gt 1 ]; then
            echo "INCOMPLETE: at least one requested scan could not be completed"
            exit 2
          fi

          if [ "$negative_status" -ne 0 ]; then
            echo "VIOLATION: immutable negative sample was not rejected with expected evidence"
            exit 1
          fi

      - name: Ratchet manifest blob pins
        env:
          BASELINE_REF: ${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha || github.event.before }}
        shell: bash
        run: |
          set -euo pipefail
          test -n "$BASELINE_REF" || {
            echo "INCOMPLETE: event has no authoritative base commit"
            exit 2
          }
          git fetch --no-tags origin "$BASELINE_REF"
          python3 scripts/ci/gate_ratchet.py \
            --baseline-id manifest-blob-pins \
            --baseline scripts/ci/baselines/manifest-blob-pins.txt \
            --baseline-ref "$BASELINE_REF" \
            --format schema \
            --command "python3 scripts/ci/check_manifest_blob_pins.py --commit HEAD | sed -n '/^MISMATCH /p; /^PATH_MISSING /p; /^INCOMPLETE /p; /^UNBOUND_BLOB_SHA256 /p'"

      - name: Self-check manifest blob pin verification
        run: |
          python3 scripts/ci/test_check_manifest_blob_pins.py
          python3 tests/test_manifest_pin_ledger.py

      - name: Self-check manifest blob-pin base resolution and negative assertion
        run: |
          set -euo pipefail
          python3 -m unittest \
```

## Example manifest (AID-2026-297, the one just repaired)
```yaml
work_item_id: AID-2026-297
title: "Repair the work-item registry migration policy, adjudication schema and inventory rules, and perform a read-only dry run"
class: DOC/GOVERNANCE
risk: R1
risk_rationale: >-
  This work defines migration policy, adjudication structure and inventory
  coverage rules, and provides a read-only migration dry run. The dry run
  does not write registry output, rewrite existing manifests, or change
  repository governance state. The work does not claim that migration has
  been performed or that any PR has been merged.
status: IMPLEMENTED
id_status: PROVISIONAL
sponsor: USER-PRINCIPAL-DELEGATED
accountable_owner: USER-PRINCIPAL-DELEGATED
acceptance_authority: NOT_ASSIGNED
attribution: "user-authorized operator (delegated by account owner)"
date: "2026-11-27"
repository: oahcom/AiMemoryBrainArchitecture
base_branch: main
base_commit_sha: "cc5d22b9126e00e3f93ffe71282554309908bc89"
tracking_issue: "#1464"

scope:
  summary: >-
    Repair and establish the work-item registry migration policy,
    adjudication schema and inventory rules, then execute a read-only
    dry run against the specified legacy source tree. Register the work
    item and its evidence in the work-item manifest population.
  in_scope:
    - "Define authoritative work-item identity extraction and conflict handling."
    - "Define explicit registry field states and field-specific authority rules."
    - "Define registered prompt digest verification and exclude executed-prompt digests from registered prompt pins."
    - "Define YAML truncation handling and preservation of raw Git blob evidence."
    - "Define migration inventory states, coverage invariants and validator behavior."
    - "Define the dry-run output contract and migration stage boundaries."
    - "Provide the registry migration policy in English and Chinese."
    - "Provide the migration inventory rules in English and Chinese."
    - "Provide the work-item adjudication schema."
    - "Provide the read-only migration tool and inventory input."
    - "Execute the specified dry run and repository validation commands."
    - "Register AID-2026-297 in the work-item INDEX."
  files_out_of_scope:
    - "Rewriting or normalizing any pre-existing work-item manifest."
    - "Writing migrated registry records during the dry run."
    - "Changing the source-tree legacy manifests."
    - "Generating or modifying INDEX from the migration script."
    - "Merging PR #1513."
    - "Claiming independent review or Owner acceptance."
  change_boundary: >-
    This work establishes migration policy, schema and inventory rules,
    and implements a read-only dry-run path. The dry run is limited to
    source tree efbdebfa and the supplied inventory. It does not write
    00-governance/registry/, modify legacy manifests, perform the registry
    migration, or merge a pull request.

evidence:
  - "Tracking issue #1464"
  - "PR #1513"
  - "Base commit cc5d22b9126e00e3f93ffe71282554309908bc89"
  - "Source tree efbdebfa"
  - "00-governance/registry-migration/policy.md"
  - "00-governance/registry-migration/policy.zh-CN.md"
  - "00-governance/registry-migration/inventory.rules.md"
  - "00-governance/registry-migration/inventory.rules.zh-CN.md"
  - "00-governance/registry-migration/inventory.yaml"
  - "00-governance/registry-adjudications/schema.json"
  - "tools/migrate_work_item_registry.py"
  - "Recorded command results in evidence.md"

documentation:
  - path: "14-ai-development/work-items/AID-2026-297/prompt-v1.md"
    relationship: reference
  - path: "14-ai-development/work-items/AID-2026-297/evidence.md"
    relationship: evidence
  - path: "14-ai-development/work-items/AID-2026-297/session-evidence.md"
    relationship: evidence
  - path: "00-governance/registry-migration/policy.md"
    relationship: normative
  - path: "00-governance/registry-migration/policy.zh-CN.md"
    relationship: reference
  - path: "00-governance/registry-migration/inventory.rules.md"
    relationship: normative
  - path: "00-governance/registry-migration/inventory.rules.zh-CN.md"
    relationship: reference
  - path: "00-governance/registry-migration/inventory.yaml"
    relationship: implementation
  - path: "00-governance/registry-adjudications/schema.json"
    relationship: schema
  - path: "tools/migrate_work_item_registry.py"
    relationship: implementation
  - path: "14-ai-development/work-items/INDEX.md"
    relationship: reference

acceptance_criteria:
  - id: AC1
    description: "The migration policy defines explicit identity and field-authority rules."
    measurement: "Review the policy document against the migration requirements."
    expected_result: >-
      Identity declarations, field states, candidate rules, prompt pin
      verification, raw evidence handling and stage boundaries are
      explicitly specified.
  - id: AC2
    description: "The inventory rules define complete source-to-inventory coverage."
    measurement: "Review the inventory rules and validator state matrix."
    expected_result: >-
      Allowed states, required registry conditions, duplicate handling,
      incomplete conditions and strict-inventory behavior are explicit.
  - id: AC3
    description: "The migration dry run is read-only and completes against the specified source tree."
    measurement: >-
      Run tools/migrate_work_item_registry.py with source tree efbdebfa,
      the supplied inventory, JSON report output and --dry-run.
    expected_result: >-
      Exit code 0; 140 items and 1680 field cells are reported; no files
      are written to 00-governance/registry/.
  - id: AC4
    description: "The repository test and document checks pass as recorded."
    measurement: "Run the commands listed in implementation.tests."
    expected_result: >-
      pytest reports 144 passed and 34 subtests passed; bilingual document
      and document-management checks report PASS.
  - id: AC5
    description: "The work item is represented by a manifest and evidence records."
    measurement: >-
      Validate the work-item manifest, required session-evidence structure,
      documentation paths and INDEX registration against the PR head tree.
    expected_result: >-
      The manifest and evidence files exist in the PR head tree, session
      evidence uses a single implementing_ai_session value and an Issue
      reference, and every documentation path resolves in that tree.

review:
  status: NOT_ASSIGNED
  note: >-
    Independent review has not been performed or recorded. The
    implementing session does not review or approve its own output.

acceptance:
  status: NOT_ASSIGNED
  record_ref: ""
  acceptance_authority: NOT_ASSIGNED

implementation:
  status: IMPLEMENTED
  summary: >-
    The migration policy, bilingual inventory rules, inventory input,
    adjudication schema and migration tool are included in PR #1513.
    The specified dry run completed with exit code 0 and reported
    140 items and 1680 field cells. Prompt digest checks reported
    8 passes and 69 failures; schema status was NOT_PRESENT/DEFERRED.
    The repository test suite reported 144 passed and 34 subtests passed.
    Bilingual document validation and document-management validation
    passed. The dry run did not write 00-governance/registry/ and did not
    rewrite existing manifests. PR #1513 has not been merged. Independent
    review has not been performed.
  pull_request: 1513
  merge_commit: ""
  implementation_commit: ""
  ci_status: NOT_CLAIMED
  files_changed:
    - 00-governance/registry-migration/policy.md
    - 00-governance/registry-migration/policy.zh-CN.md
    - 00-governance/registry-migration/inventory.rules.md
    - 00-governance/registry-migration/inventory.rules.zh-CN.md
    - 00-governance/registry-migration/inventory.yaml
    - 00-governance/registry-adjudications/schema.json
    - tools/migrate_work_item_registry.py
    - 14-ai-development/work-items/AID-2026-297/manifest.yaml
    - 14-ai-development/work-items/AID-2026-297/prompt-v1.md
    - 14-ai-development/work-items/AID-2026-297/evidence.md
    - 14-ai-development/work-items/AID-2026-297/session-evidence.md
    - 14-ai-development/work-items/INDEX.md
  tests:
    - "python tools/migrate_work_item_registry.py --source-tree efbdebfa --inventory 00-governance/registry-migration/inventory.yaml --output 00-governance/registry --dry-run --report json (exit 0; items=140; field_cells=1680; prompt_sha256 pass=8 / fail=69; schema=NOT_PRESENT/DEFERRED)"
    - "python -m pytest tests -q (144 passed, 34 subtests passed)"
    - "python scripts/check_bilingual_docs.py (PASS)"
    - "python scripts/check_document_management.py --require-changed origin/main (PASS)"
    - "python scripts/ci/check_work_item_manifest_schema.py --tree HEAD --baseline 14-ai-development/reports/work-item-manifest-ac4-baseline.json"

session_evidence:
  - role: IMPLEMENTER
    issue_refs:
      - "#1464"
    implementing_ai_session: NOT_RECORDED
    executed_prompt_snapshot_file: 14-ai-development/work-items/AID-2026-297/prompt-v1.md
    executed_prompt_sha256: bb40415cce14edde08a0753e6c4c3ded9060c67fa7bef0e49bb64fbfa15d52d6
    executed_prompt_bytes: 7572
    executed_prompt_provenance: NOT_VERIFIED
    session_reference_status: NOT_RECORDED
    session_evidence_ref: 14-ai-development/work-items/AID-2026-297/session-evidence.md
```

## INDEX.md header + last 3 rows
```
---
document_metadata:
  domain: ai-development
...
| [AID-2026-342](AID-2026-342/manifest.yaml) | Resolve non-blob source-revision references in bilingual memory-brain guide mirrors | USER-PRINCIPAL-DELEGATED | GOV/CI / R1 | DISPATCHED 閳?canonical guide source materialised; two NON_BLOB entries repaired; ratchet retired to a hard gate | 14-ai-development/work-items/AID-2026-342/evidence.md | 03-memory-brain/memory-brain-guide.md; docs/en|zh-CN/03-memory-brain/memory-brain-guide.md; .github/workflows/repository-hygiene.yml; scripts/ci/baselines/source-revision-pointers.txt (deleted) | NOT_ASSIGNED 閳?independent exact-Head review not recorded | PENDING 閳?CI and exact-Head verification not run; no Owner acceptance asserted |
| [AID-2026-007](AID-2026-007/manifest.yaml) | Add session identity ratchet with shrink-only baseline and explicit Git-verified bootstrap | USER-PRINCIPAL-DELEGATED | GATE/CI / R2 | IMPLEMENTED; acceptance NOT_ASSIGNED | [prompt-v1](AID-2026-007/prompt-v1.md); provenance NOT_VERIFIED | `feat(gov): add a session-identity ratchet with a shrink-only baseline (AID-PENDING)`; `feat(gov): require an explicit git-verified bootstrap for the session-identity baseline (AID-PENDING)`; `docs(gov): align the session-identity design with the git-verified bootstrap (AID-PENDING)`; `work-item(AID-2026-007): register the session-identity ratchet`; `docs(gov): refresh session-identity baseline evidence and work-item record`; checker, tests, shrink-only baseline, workflow, design, three bilingual files (`session-identity-ratchet.md`, `.en.md`, `.zh-CN.md`) and governance record | NOT_ASSIGNED | NOT_ASSIGNED |
| [AID-2026-344](AID-2026-344/manifest.yaml) | Make prompt-to-commit traceability evidence-accurate and preserve the existing ratchet | USER-PRINCIPAL-DELEGATED | GATE/TEST / R1 | DISPATCHED 閳?checker and tests revised after coordinator ROUND 1; lifecycle, prompt-path, CLI and population semantics corrected; rebuilt under 341 because AID-2026-327 is occupied by #1495; coordinator re-execution recorded; `id_status: PROVISIONAL` | `AID-2026-344-PROMPT` v1 閳?`prompt-v1.md`; structured task snapshot; recorded-snapshot SHA-256 pinned in the manifest; original dispatch payload SHA-256 and byte count `NOT_VERIFIED` | CHECKER + TESTS + EVIDENCE 閳?strict immutable-pin traceability kept distinct from historical 138-row digest-match/ancestor intersection; full Git-tree audit population retained; no CI success or merge claimed | NOT_ASSIGNED 閳?independent exact-Head review not recorded | PENDING 閳?`TESTS: EXECUTED_BY_COORDINATOR_NOT_IN_CI` (14 tests, exit 0); no Owner acceptance asserted |
```

<!-- round 2 : N25b-confirm-AID-2026-033.md -->

# 纭瑁佸喅锛屽苟璇风粰鍑哄畬鏁翠氦浠橀泦

## 1. 浣犵殑鍏抽敭瑁佸喅锛氭帴鍙?
銆屽彲瑙ｆ瀽浣嗛潪绁栧厛鐨?ledger `repin_commit` 浠?`INCOMPLETE` 鏀逛负 `VIOLATION`銆嶁€斺€?*鎺ュ彈**銆?
鐞嗙敱涓庝綘涓€鑷达紝骞惰ˉ涓ゆ潯锛?
- 瀹?*纭畾鎬у彲璇嗗埆**锛氳鍙栨垚鍔熴€佽В鏋愭垚鍔熴€佺鍏堝叧绯诲彲鍒ゅ畾銆傛妸瀹冨綊绫讳负銆屼笉鍙祴閲忋€嶆槸鎶婃不鐞嗚繚渚嬩吉瑁呮垚宸ュ叿鏁呴殰锛屽鑷村畠鏃犳硶杩涘叆浠讳綍鍙瘮闆嗗悎銆?- 瀹?*涓嶉檷浣庝弗鏍煎害**锛氳杩濅緥杩涘叆 `V(ref)`锛屼换浣?PR 鑻ュ紩鍏ユ柊鐨勫潖閿氱偣锛宍NEW` 闈炵┖锛屼粛鐒剁孩锛涜礋鏍锋湰浠嶇粷瀵瑰垽瀹氾紱`gate_ratchet.py` 鐨?shrink-only 璇箟涓嶅姩銆?
鐪熸鐨勪笉鍙祴閲忎繚鎸?exit 2锛欸it 瀵硅薄缂哄け銆乊AML 涓嶅彲瑙ｆ瀽銆佸繀瑕佸巻鍙蹭笉鍙銆?
## 2. 涓€涓綘娌＄湅鍒扮殑缁嗚妭锛堜細鏀瑰彉浣犵殑 EDIT锛?
`repository-hygiene.yml` 鐨?step 6 閲岋紝**`candidate_status=1` 鏈潵灏变笉鑷村懡**鈥斺€斿彧鏈?`-gt 1` 鎵?`exit 2`锛?
```bash
if [ "$base_status" -gt 1 ] || [ "$negative_status" -gt 1 ] || [ "$candidate_status" -gt 1 ]; then
  echo "INCOMPLETE: at least one requested scan could not be completed"; exit 2
fi
if [ "$negative_status" -ne 0 ]; then
  echo "VIOLATION: immutable negative sample was not rejected with expected evidence"; exit 1
fi
```

鐪熸鐨?pin 鍒ゅ喅鍦?**step 7** `gate_ratchet.py`锛坄--baseline-ref "$BASELINE_REF"`锛屾瘮杈?candidate 涓?base 鐨?baseline锛夈€?
鎵€浠ヤ綘鐨?EDIT 蹇呴』鏄庣‘杩欎笁鐐癸紝涓嶈鍚硦锛?
1. step 6 鐨勮亴璐ｆ敹绐勪负銆屽彲娴嬮噺鎬?+ base 鍙娴嬨€嶏紝**涓嶅啀鎵挎媴 pin 鍒ゅ喅**锛?2. `base_status` 涓嶅弬涓?`exit 2`锛屾敼涓?`::warning::` + `$GITHUB_STEP_SUMMARY`锛堝啓鏄?ref 涓庡叿浣撹繚渚嬮敭锛夛紱
3. `candidate` 鍦?step 6 鐢?`--diff-base "$BASE_SHA"`锛宍candidate_status=2` 浠?fail closed锛泂tep 7 鍘熸牱淇濈暀銆?
## 3. 鐮村眬鐐瑰繀椤诲啓杩?PR 姝ｆ枃

杩欐鍐荤粨鐨勯棴鐜槸锛?
> base 鍧?鈫?姣忎釜 PR 鐨勫€欓€夋爲涔熷潖 鈫?姣忎釜 PR 閮界孩 鈫?**杩炪€屼慨 base 鐨勯偅涓?PR銆嶄篃绾?* 鈫?鍞竴鍑鸿矾鏄叧鎺?`enforce_admins`锛堝疄娴?15:28 灏辨槸杩欐牱鍚堢殑 #1543锛夈€?
宸垎妯″紡涓嬶紝淇?base 鐨?PR 鐩稿 base **娌℃湁鏂板杩濅緥**锛堢敋鑷冲噺灏戜簡锛夛紝鍥犳缁库€斺€?*姝婚攣鍦ㄦ暟瀛︿笂娑堝け**銆傝鎶婅繖涓€娈典綔涓?PR 姝ｆ枃鐨勩€屼负浠€涔堣繖鏄慨姝婚攣鑰屼笉鏄斁瀹芥爣鍑嗐€嶇殑鏍稿績璁烘嵁锛屽苟闄勪笂瀹炴祴鏁板瓧锛?2 娆¤繛绾€?55 鍒嗛挓銆乣enforce_admins` 琚疆 false 鍚庢墠鍚堝叆銆?
## 4. tracking issue

manifest 閲屽厛鍐欏崰浣?`{{TRACKING_ISSUE}}`锛堝舰濡?`#<n>`锛夈€?*鍚屾椂缁欏嚭 Issue 鏍囬涓庢鏂?*锛堚墹3000 瀛楄妭锛屽惈浜嬫晠鏃堕棿绾夸笌宸垎鍒ゆ嵁锛夛紝鎴戠敤 REST 鍒涘缓鍚庢妸鐪熷疄缂栧彿鍥炲～锛屼笉瑕佺紪閫犳暟瀛椼€?
## 5. 鐜板湪璇风粰鍑哄畬鏁翠氦浠橀泦

鎸夐『搴忥紝姣忓潡鐢ㄦ寚瀹氭爣璁板寘瑁癸細

1. `===FILE=== scripts/ci/failure_set_diff.py` 鈥斺€?鍏变韩鍘熻銆傚繀椤诲惈锛歚compare_failure_sets()`銆佹瘮杈冮敭鏋勯€犮€侀噸澶嶉敭澶勭悊锛堥噸澶嶆垨鏃犳硶纭畾 鈫?2锛夈€佷互鍙婁竴涓?`main()` 鑷锛坄python scripts/ci/failure_set_diff.py --self-check` 鍙敤锛夈€?2. `===EDIT=== scripts/ci/check_manifest_blob_pins.py` 鈥斺€?鑷冲皯涓ゅ潡锛歚Incomplete` 鈫?`Violation` 鐨勯噸鍒嗙被锛堝惈 `verify()` 璁℃暟閫昏緫锛夛紝浠ュ強 `--diff-base` 鐨?CLI 涓庤皟鐢ㄨ矾寰勩€傜粰鍑?*缁撴瀯鍖?finding 鐨勮緭鍑哄舰鎬?*锛堟柊澧?`--format json` 杩樻槸澶嶇敤鐜版湁琛岋紵蹇呴』璁?`--diff-base` 鑳芥嬁鍒扮ǔ瀹氶敭锛岃€屼笉鏄В鏋?stdout 閲岀殑 `declared=`/`actual=`锛夈€?3. `===EDIT=== .github/workflows/repository-hygiene.yml` 鈥斺€?鎸夌 2 鑺傜殑涓夌偣銆?4. `===FILE=== scripts/ci/test_failure_set_diff.py` 涓庡 `test_check_manifest_blob_pins.py` 鐨?`===EDIT===` 鈥斺€?鍏?鈮? 涓祴璇曪紝瑕嗙洊锛氬樊鍒嗙┖銆佸樊鍒嗛潪绌恒€乥ase 涓嶅彲瑙ｆ瀽銆乧andidate 涓嶅彲瑙ｆ瀽銆乥ase 鍚繚渚嬭€?candidate 淇帀锛堢豢锛夈€乧andidate 鏂板涓€鏉★紙绾級銆佸悓涓€杩濅緥鎹㈣鍙凤紙缁匡級銆侀噸澶嶉敭锛?锛夈€佽礋鏍锋湰浠嶇粷瀵瑰垽瀹氥€乣origin/main` 涓嶅洖褰掋€?5. 鍙樺紓涓ら」锛歁1 璁╁樊鍒嗘妸 base 杩濅緥绠楄繘鏉ワ紙蹇呴』绾級锛汳2 璁╁樊鍒嗗拷鐣?candidate 鏂板锛堝繀椤荤孩锛夈€傜粰鍑?*鍙樺紓鐨勭‘鍒囦唬鐮佹敼娉?*锛堝摢涓€琛屾敼鎴愪粈涔堬級锛屼究浜庢垜鏈烘鎵ц涓庤繕鍘熴€?6. 鏈湴楠屾敹鍛戒护锛堝彲鐩存帴澶嶅埗杩愯锛夛紝璇佹槑 (a)(b)(c) 涓夋儏褰€傛敞鎰忔湰鏈烘槸 **Windows PowerShell**锛岀姝?`wsl`锛涘懡浠ら噷鑻ョ敤 `python` 鑰岄潪 `python3` 璇锋敞鏄庛€?7. `===FILE===` 鍥涗釜宸ヤ綔椤规枃浠?+ `===EDIT=== 14-ai-development/work-items/INDEX.md` 涓€琛岋紙9 鍒楋紝鐘舵€?`DRAFT`锛夈€?8. `===PR===` 鏍囬 + 姝ｆ枃銆?
绾︽潫涓嶅彉锛歫ob `name:` 淇濇寔 `Repository hygiene (hard gate)`锛涗笉鏂板 required context锛涗笉鏂板 workflow 鏂囦欢锛涗笉鏀逛粬浜哄伐浣滈」銆?

<!-- round 3 : N25c-fullfile-AID-2026-033.md -->

# 浜や粯闆嗚ˉ姝ｏ細瑕併€屾暣鏂囦欢鏇挎崲銆嶏紝涓嶈鏁ｆ枃鐗囨

浣犱笂涓€杞殑浜や粯闆嗛噷锛宍failure_set_diff.py`銆佷袱涓祴璇曟枃浠躲€佸洓涓伐浣滈」鏂囦欢銆丳R 姝ｆ枃銆亀orkflow EDIT 閮藉彲浠ョ敤銆備絾 **`check_manifest_blob_pins.py` 鐨勪慨鏀瑰彧缁欎簡鏁ｆ枃 + 鐗囨**锛屾垜鏃犳硶鏈烘钀界洏銆傚師鍥犳槸鎴戜笂涓€杞病鏈夋妸璇ユ枃浠剁殑鍏ㄦ枃缁欎綘鈥斺€旇繖鏄垜鐨勯棶棰樸€傝繖娆″叏鏂囬檮鍦ㄦ湯灏俱€?
## 钀界洏鍓嶆垜瀹炴祴鍑虹殑涓や釜娲烇紙蹇呴』鍦ㄨ繖娆＄殑浜や粯閲岄棴鎺夛級

### 娲?1锛歚VIOLATION` 琛屼笉鍦?step 7 鐨勮繃婊ら噷

step 7 鐜板湪鏄細

```yaml
--command "python3 scripts/ci/check_manifest_blob_pins.py --commit HEAD | sed -n '/^MISMATCH /p; /^PATH_MISSING /p; /^INCOMPLETE /p; /^UNBOUND_BLOB_SHA256 /p'"
```

鑰屾鏌ュ櫒**宸茬粡**鍦ㄥ洓澶勬墦鍗?`VIOLATION ...`锛坄unledgered pin transition`銆乣ledger row does not authorize actual`銆乣ledger repin is not a matching first-parent`銆乣VIOLATION ledger=<path>: <exc>`锛夈€傝繖浜涜琚?sed 涓㈡帀锛?*浠庢潵娌℃湁杩涜繃 ratchet 鐨勬瘮杈冮泦**銆?
鍚庢灉锛氫綘寤鸿鎶娿€岄潪绁栧厛閿氱偣銆嶉噸鍒嗙被涓?`VIOLATION`锛屽鏋滀笉鍚屾椂鎶?`VIOLATION` 鍔犺繘杩囨护锛岄噸鍒嗙被绛変簬**鎶婅杩濅緥浠?ratchet 瑙嗛噹閲屽垹闄?*鈥斺€旀瘮鐜板湪鏇寸碂銆?
鎴戝疄娴嬩簡褰撳墠 main锛坄87c4ae9d0`锛夛細

```
exit=1
MISMATCH 0 / PATH_MISSING 2 / INCOMPLETE 0 / UNBOUND_BLOB_SHA256 0 / VIOLATION 0
```

`VIOLATION` 璁℃暟涓?0锛屾墍浠?*鐜板湪**鎶?`VIOLATION` 鍔犺繘杩囨护涓嶄細缁?main 鍒堕€犳柊鐨?ratchet 鏉＄洰銆傝鍦ㄤ氦浠橀噷鍖呭惈杩欎釜杩囨护淇敼锛屽苟缁欏嚭銆屽姞涓婁箣鍚?main 浠嶇劧缁裤€嶇殑鏈湴楠岃瘉鍛戒护銆?
### 娲?2锛歚candidate_status` 鐨勮嚧鍛芥€ц涔?
浣犵粰鐨?workflow NEW 閲岋細

```bash
if [ "$candidate_status" -gt 1 ]; then ... exit 2; fi
```

鍗?`candidate_status=1`锛堝樊鍒嗗彂鐜版柊澧炶繚渚嬶級鍦?step 6 **涓嶈嚧鍛?*锛屼緷璧?step 7 鐨?ratchet 鍏滃簳銆傝鏄庣‘鍥炵瓟骞跺啓杩?`===DECISION===`锛?
1. 宸垎 `NEW 鈮?鈭卄锛坋xit 1锛夊湪 step 6 涓嶈嚧鍛芥椂锛宻tep 7 鐨?ratchet 鑳藉惁 100% 瑕嗙洊鍚屼竴鎵规柊澧炶繚渚嬶紵濡傛灉涓嶈兘锛屽摢浜涚被鍨嬬殑杩濅緥浼氭紡锛?2. 鑻ヤ細婕忥紝step 6 鏄惁搴旇鎶?`candidate_status -eq 1` 涔熷垽姝伙紵缁欏嚭浣犵殑瑁佸喅涓庣悊鐢憋紙娉ㄦ剰锛氳繖浼氳 step 6 涓?step 7 鑱岃矗閲嶅彔锛屼絾涔熷彲鑳芥洿瀹夊叏锛夈€?
鎴戝€惧悜锛?*step 6 鍙垽銆屽彲娴嬮噺鎬с€嶏紙>1 鑷村懡锛夛紝宸垎缁撴灉 `NEW` 鐢?step 7 鐨?ratchet 鍒?*鈥斺€斿洜涓?ratchet 鏈?baseline 璇箟锛岃兘鍖哄垎銆屾柊澧炪€嶄笌銆屽瓨閲忋€嶃€備絾杩欒姹傝繃婊や慨鏀瑰繀椤诲悓鎵硅惤鍦般€傝瑁佸喅銆?
## 杩欐瑕佺殑浜や粯鏍煎紡锛堢‖瑕佹眰锛?
- **鏁存枃浠舵浛鎹?*鐢?`===FILE=== <path>` + 鍏ㄦ枃 + `===END===`锛屼笉瑕?`FIND/NEW`锛屼笉瑕佹暎鏂囩墖娈点€?- 闇€瑕佹敼鐨勬枃浠剁粰**瀹屾暣鏈€缁堝唴瀹?*锛堟垜鑳界洿鎺?`Set-Content` 钀界洏锛夈€?- 鍙繚鐣?`===EDIT===` 缁?`INDEX.md`锛堝崟琛屾彃鍏ワ紝FIND 鍞竴锛夈€?
璇锋寜椤哄簭缁欙細

1. `===FILE=== scripts/ci/check_manifest_blob_pins.py` 鈥斺€?瀹屾暣鏈€缁堢増鏈€傚繀椤诲寘鍚細
   - 鍏变韩鍘熻鐨勫鍏ワ紙`scripts/ci` 浣滀负鑴氭湰鐩綍杩愯鏃剁殑瀵煎叆鏂瑰紡锛岄渶涓庣幇鏈夋枃浠堕噷鍏跺畠 import 鐨勯鏍间竴鑷达級锛?   - 闈炵鍏堥敋鐐归噸鍒嗙被涓?violation锛?   - 缁撴瀯鍖?findings + `--format json`锛?   - `--diff-base REF`锛?   - 鐜版湁鍏ㄩ儴琛屼负涓嶅洖褰掞紙`--commit` 鍗曠嫭浣跨敤鏃剁殑閫€鍑虹爜涓庤緭鍑鸿淇濇寔涓嶅彉锛夈€?2. `===FILE=== .github/workflows/repository-hygiene.yml` 鈥斺€?瀹屾暣鏈€缁堢増鏈紝鍚?step 6 閲嶅啓涓?step 7 杩囨护淇敼銆?3. `===FILE=== scripts/ci/test_check_manifest_blob_pins.py` 鈥斺€?瀹屾暣鏈€缁堢増鏈紙鍚綘涓婁竴杞粰鐨?8+ 娴嬭瘯锛夈€?4. `===FILE=== scripts/ci/test_failure_set_diff.py` 鈥斺€?鑻ヤ笌涓婁竴杞竴鑷村氨閲嶅彂涓€娆★紝渚夸簬鎴戞暣鏂囦欢瑕嗙洊銆?5. `===EDIT=== 14-ai-development/work-items/INDEX.md` 鈥斺€?鍗曡鎻掑叆銆?6. `===DECISION===` 鈥斺€?涓婇潰娲?2 鐨勪袱闂?+ 浣犳槸鍚︿慨鏀逛簡涓婁竴杞殑 `failure_set_diff.py`锛堣嫢鏀逛簡锛岄噸鍙戞暣鏂囦欢锛夈€?
## 鐜涓庣害鏉燂紙涓嶅彉锛?
- 鏈満 **Windows PowerShell**锛岀姝?`wsl` / `bash -lc` / Linux 璺緞銆傚懡浠ら噷鐢?`python` 涓嶆槸 `python3`銆?- job `name:` 蹇呴』淇濇寔 `Repository hygiene (hard gate)`锛涗笉鏂板 required context锛涗笉鏂板 workflow 鏂囦欢锛涗笉鏀逛粬浜哄伐浣滈」銆?- 褰撳墠 `origin/main = 87c4ae9d0`锛堜粛鍦ㄥ揩閫熸帹杩涳紝`base_commit_sha` 鎴戝湪钀界洏鏃跺～鐪熷疄鍊硷紝浣犵敤鍗犱綅 `{{BASE_SHA}}`锛夈€?- 璐熸牱鏈粛缁濆鍒ゅ畾銆俙gate_ratchet.py` 鐨?shrink-only 璇箟涓嶅姩銆?- 濡傛灉浣犺涓恒€屾暣鏂囦欢鏇挎崲銆嶄細璁?diff 杩囧ぇ鑰岄毦浠ュ鏌ワ紝鍙互鍦ㄦ鏂囬噷闄勪竴娈点€屾湰鏂囦欢鐩稿 main 鐨勫彉鏇存憳瑕併€嶏紝浣嗕氦浠樼墿浠嶅繀椤绘槸鏁存枃浠躲€?
---

# 褰撳墠鏂囦欢鍏ㄦ枃

## `scripts/ci/check_manifest_blob_pins.py`锛坢ain 鐗堬紝978 琛岋級

``python
#!/usr/bin/env python3
"""Verify manifest blob pins against committed Git objects and their append-only ledger.

Exit status:
  0 PASS
  1 VIOLATION (a pin mismatch, a declared path is missing, an unbound
    blob_sha256 declaration, or an unledgered pin transition)
  2 INCOMPLETE (required Git data, commit history, or ledger evidence is unavailable)
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


MANIFEST_ROOT = "14-ai-development/work-items"
BASELINE_PATH = "scripts/ci/baselines/manifest-blob-pins.txt"
LEDGER_PATH = "scripts/ci/manifest-pin-ledger.md"

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
BASELINE_COMMIT_RE = re.compile(r"Measured against main ([0-9a-f]{40})\.")

# A blob_sha256 declaration is a claim about committed file bytes. The name
# token may carry a qualifier suffix (model_blob_sha256_lf); the declaration
# still needs a path binding. An unbound declaration is a violation, not an
# out-of-scope field.
BLOB_SHA256_KEY = re.compile(
    r"^(?P<base>(?:.*_)?)blob_sha256(?:_[a-z0-9]+)*$"
)

LEDGER_HEADER = (
    "manifest",
    "field",
    "path",
    "previous_pin",
    "new_pin",
    "repin_commit",
)
LEDGER_SEPARATOR = re.compile(
    r"^\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*){5}\|?$"
)


class Incomplete(Exception):
    """The checker cannot establish a trustworthy result."""


class Violation(Exception):
    """A declared path is absent or a pin transition is unauthorized."""


@dataclass(frozen=True)
class Pin:
    manifest: str
    field: str
    path: str
    declared: str
    source_commit: str
    algorithm: str = "git"

    @property
    def identity(self) -> tuple[str, str, str]:
        return (self.manifest, self.field, self.path)

    @property
    def value_identity(self) -> tuple[str, str, str, str]:
        return (*self.identity, self.algorithm)


@dataclass(frozen=True)
class LedgerRecord:
    manifest: str
    field: str
    path: str
    previous_pin: str
    new_pin: str
    repin_commit: str

    @property
    def identity(self) -> tuple[str, str, str]:
        return (self.manifest, self.field, self.path)

    @property
    def algorithm(self) -> str:
        if self.previous_pin.isdigit() and self.new_pin.isdigit():
            return "bytes"
        if HEX64.fullmatch(self.previous_pin) and HEX64.fullmatch(self.new_pin):
            return "sha256"
        return "git"

    @property
    def value_identity(self) -> tuple[str, str, str, str]:
        return (*self.identity, self.algorithm)


class Git:
    def __init__(self, root: Path):
        self.root = root

    def run(self, *args: str) -> bytes:
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git: {exc}") from exc
        if result.returncode:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise Incomplete(
                detail or f"git {' '.join(args)} failed ({result.returncode})"
            )
        return result.stdout

    def resolve_commit(self, ref: str, description: str = "commit") -> str:
        if not isinstance(ref, str) or not ref.strip():
            raise Incomplete(f"{description} is absent")
        try:
            resolved = self.run(
                "rev-parse", "--verify", f"{ref.strip()}^{{commit}}"
            ).decode("ascii", "strict").strip()
        except (Incomplete, UnicodeError) as exc:
            raise Incomplete(
                f"{description} cannot be resolved: {ref!r}"
            ) from exc
        if not HEX40.fullmatch(resolved):
            raise Incomplete(
                f"{description} did not resolve to a full commit SHA: {ref!r}"
            )
        return resolved

    def object_bytes(self, commit: str, path: str) -> bytes:
        """Read a blob from a commit tree, distinguishing absent paths from bad commits."""
        if not isinstance(path, str) or not path.strip():
            raise Violation("PATH_MISSING path=<not-declared>")
        resolved = self.resolve_commit(commit, f"source commit for {path}")
        spec = f"{resolved}:{path}"
        try:
            result = subprocess.run(
                ["git", "cat-file", "blob", spec],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot read Git blob {spec}: {exc}") from exc
        if result.returncode:
            raise Violation(f"PATH_MISSING path={path}")
        return result.stdout

    def has_path(self, commit: str, path: str) -> bool:
        """Test tree membership without turning an expected absent path into an error."""
        resolved = self.resolve_commit(commit)
        result = subprocess.run(
            ["git", "cat-file", "-e", f"{resolved}:{path}"],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            return True
        self.run("cat-file", "-e", f"{resolved}^{{commit}}")
        return False

    def first_parent(self, commit: str) -> str | None:
        resolved = self.resolve_commit(commit)
        fields = self.run("rev-list", "--parents", "-n", "1", resolved)
        parts = fields.decode("ascii", "strict").strip().split()
        if len(parts) < 2:
            return None
        if not HEX40.fullmatch(parts[1]):
            raise Incomplete(f"invalid first parent for commit {resolved}")
        return parts[1]

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        a = self.resolve_commit(ancestor, "ancestor commit")
        d = self.resolve_commit(descendant, "descendant commit")
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", a, d],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            return True
        if result.returncode == 1:
            return False
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise Incomplete(detail or f"cannot establish ancestry: {a} -> {d}")

    def first_parent_commits(self, older: str, newer: str) -> list[str]:
        old = self.resolve_commit(older, "history start")
        new = self.resolve_commit(newer, "history end")
        if not self.is_ancestor(old, new):
            raise Incomplete(f"history start {old} is not an ancestor of {new}")
        output = self.run(
            "rev-list", "--first-parent", "--reverse", f"{old}..{new}"
        )
        commits = [
            line.strip()
            for line in output.decode("ascii", "strict").splitlines()
            if line.strip()
        ]
        for commit in commits:
            if not HEX40.fullmatch(commit):
                raise Incomplete(
                    f"invalid commit in first-parent history: {commit!r}"
                )
        return commits

    def changed_manifest_paths(self, parent: str, commit: str) -> list[str]:
        output = self.run(
            "diff", "--name-only", "--diff-filter=ACMR",
            parent, commit, "--", MANIFEST_ROOT,
        )
        return sorted(
            path for path in output.decode("utf-8", "strict").splitlines()
            if path.startswith(MANIFEST_ROOT + "/")
            and path.endswith("/manifest.yaml")
        )


def git_blob_sha(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def as_mapping(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def pointer_token(key: Any) -> str:
    return str(key).replace("~", "~0").replace("/", "~1")


def walk_declarations(node: Any, pointer: str = ""):
    """Yield (JSON pointer, field, value, containing mapping) for blob_sha256 keys."""
    stack = [(pointer, node)]
    while stack:
        ptr, current = stack.pop()
        if isinstance(current, dict):
            for key, value in current.items():
                child = f"{ptr}/{pointer_token(key)}"
                if isinstance(key, str) and BLOB_SHA256_KEY.match(key):
                    yield child, key, value, current
                stack.append((child, value))
        elif isinstance(current, list):
            for index, value in enumerate(current):
                stack.append((f"{ptr}/{index}", value))


def bind_blob_sha256_path(container: dict, field: str) -> tuple[str | None, str | None]:
    """Find the path bound to a blob_sha256 declaration in its own mapping only."""
    match = BLOB_SHA256_KEY.match(field)
    if not match:
        return None, None

    base = match.group("base").rstrip("_")
    names = [f"{base}_path", f"{base}_file"] if base else []

    for name in names + ["path", "file"]:
        value = container.get(name)
        if nonempty(value):
            return name, value.strip()

    # A bare base key ("root" for "root_blob_sha256") counts only when its
    # value reads as a path, so a description string cannot be mistaken for one.
    value = container.get(base) if base else None
    if nonempty(value) and (
        "/" in value or re.search(r"\.[A-Za-z0-9]{1,8}$", value)
    ):
        return base, value.strip()

    return None, None


def discover_manifests(git: Git, commit: str) -> list[str]:
    names = git.run(
        "ls-tree", "-r", "--name-only", git.resolve_commit(commit)
    ).decode("utf-8", "strict").splitlines()
    return sorted(
        path for path in names
        if path.startswith(MANIFEST_ROOT + "/")
        and path.endswith("/manifest.yaml")
    )


def extract_manifest_pins(
    manifest_path: str,
    document: dict,
    default_commit: str,
) -> list[Pin]:
    """Extract supported path/digest pairs, preserving the declared field name."""
    pins: list[Pin] = []

    def add(
        field: str,
        path: Any,
        declared: Any,
        source_commit: Any = None,
        algorithm: str = "git",
    ) -> None:
        if declared is None or (
            isinstance(declared, str) and not declared.strip()
        ):
            return
        normalized_path = path.strip() if isinstance(path, str) else ""
        if algorithm == "bytes":
            if isinstance(declared, bool) or not isinstance(declared, (int, str)):
                declared_text = repr(declared)
            else:
                declared_text = str(declared).strip()
        else:
            declared_text = (
                declared.strip() if isinstance(declared, str) else repr(declared)
            )
        pins.append(
            Pin(
                manifest=manifest_path,
                field=field,
                path=normalized_path,
                declared=declared_text,
                source_commit=(
                    source_commit.strip()
                    if isinstance(source_commit, str) and source_commit.strip()
                    else default_commit
                ),
                algorithm=algorithm,
            )
        )

    for path_key, digest_key in (
        ("root", "root_blob"),
        ("en_mirror", "en_mirror_blob"),
        ("zh_cn_mirror", "zh_cn_mirror_blob"),
    ):
        if digest_key in document:
            add(f"index.{path_key}", document.get(path_key), document.get(digest_key))

    for index, item in enumerate(document.get("gate_a_reconstruction", []) or []):
        if not isinstance(item, dict) or "reconstructed_root_blob" not in item:
            continue
        source = item.get("source_commit") or item.get("commit")
        if not source and nonempty(item.get("note")):
            match = re.search(r"\bcommit\s+([0-9a-f]{40})\b", item["note"])
            source = match.group(1) if match else None
        add(
            f"gate_a_reconstruction[{index}].root",
            item.get("root"),
            item.get("reconstructed_root_blob"),
            source,
        )

    source_evidence = as_mapping(document.get("baseline_and_source_evidence"))
    authored_indexes = source_evidence.get(
        "authored_indexes", document.get("authored_indexes", [])
    )
    for index, item in enumerate(authored_indexes or []):
        if not isinstance(item, dict):
            continue
        for path_key, digest_key in (
            ("root", "root_blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        ):
            if digest_key in item:
                add(
                    f"authored_indexes[{index}].{path_key}",
                    item.get(path_key),
                    item.get(digest_key),
                )

    for index, item in enumerate(document.get("related_evidence", []) or []):
        if not isinstance(item, dict):
            continue
        for path_key, digest_key in (
            ("path", "blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        ):
            if digest_key in item:
                add(
                    f"related_evidence[{index}].{path_key}",
                    item.get(path_key),
                    item.get(digest_key),
                )

    if "evidence_blob" in document:
        add("evidence_file", document.get("evidence_file"), document.get("evidence_blob"))

    if "d_source_blobs" in document:
        source = document.get("d_source_commit")
        entries = document.get("d_source_blobs")
        if isinstance(entries, list):
            for index, entry in enumerate(entries):
                if not isinstance(entry, str) or ":" not in entry:
                    add(f"d_source_blobs[{index}]", "", repr(entry), source)
                    continue
                name, digest = entry.rsplit(":", 1)
                add(f"d_source_blobs[{index}]", name.strip(), digest.strip(), source)

    prompt = as_mapping(document.get("prompt"))
    if "prompt_sha256" in prompt:
        add(
            "prompt.prompt_file",
            prompt.get("prompt_file"),
            prompt.get("prompt_sha256"),
            algorithm="sha256",
        )
    if "prompt_bytes" in prompt:
        add(
            "prompt.prompt_file",
            prompt.get("prompt_file"),
            prompt.get("prompt_bytes"),
            algorithm="bytes",
        )

    for index, item in enumerate(document.get("session_evidence", []) or []):
        if not isinstance(item, dict):
            continue
        field = f"session_evidence[{index}].executed_prompt_snapshot_file"
        path_key = "executed_prompt_snapshot_file"
        if "executed_prompt_sha256" in item:
            add(
                field, item.get(path_key), item.get("executed_prompt_sha256"),
                algorithm="sha256",
            )
        if "executed_prompt_bytes" in item:
            add(
                field, item.get(path_key), item.get("executed_prompt_bytes"),
                algorithm="bytes",
            )
    return pins


def load_manifest_pins(
    git: Git,
    commit: str,
    manifest_path: str,
) -> list[Pin]:
    resolved = git.resolve_commit(commit)
    raw = git.object_bytes(resolved, manifest_path)
    try:
        document = yaml.safe_load(raw.decode("utf-8"))
    except (UnicodeError, yaml.YAMLError) as exc:
        raise Incomplete(
            f"cannot parse manifest {manifest_path} at {resolved}: {exc}"
        ) from exc
    if not isinstance(document, dict):
        raise Incomplete(
            f"manifest {manifest_path} at {resolved} is not a YAML mapping"
        )
    return extract_manifest_pins(manifest_path, document, resolved)


def read_all_pins(git: Git, commit: str) -> tuple[list[str], list[Pin]]:
    resolved = git.resolve_commit(commit)
    manifests = discover_manifests(git, resolved)
    if not manifests:
        raise Incomplete(f"no manifests found in commit {resolved}")
    pins: list[Pin] = []
    for manifest_path in manifests:
        pins.extend(load_manifest_pins(git, resolved, manifest_path))
    return manifests, pins


def verify_blob_sha256_declarations(
    git: Git,
    commit: str,
    manifests: list[str],
) -> tuple[int, int, int, int, int, int, list[str]]:
    """Verify every non-empty blob_sha256 declaration in every manifest.

    These declarations are deliberately kept outside the append-only ledger
    identity model. They are independently checked against the candidate
    commit's file bytes and cannot silently become ledger-authorized pins.
    """
    pins = ok = mismatch = missing = incomplete = unbound = 0
    problems: list[str] = []

    for manifest_path in manifests:
        try:
            raw = git.object_bytes(commit, manifest_path)
            document = yaml.safe_load(raw.decode("utf-8"))
        except (UnicodeError, yaml.YAMLError, Incomplete, Violation) as exc:
            # The normal manifest loader already checks this input. Keep this
            # second pass fail-closed if the tree cannot be read consistently.
            incomplete += 1
            problems.append(f"INCOMPLETE manifest={manifest_path}: {exc}")
            continue

        if not isinstance(document, dict):
            incomplete += 1
            problems.append(
                f"INCOMPLETE manifest={manifest_path}: top-level YAML is not a mapping"
            )
            continue

        for pointer, field, declared, container in walk_declarations(document):
            # Empty/null placeholders are not blob identities.
            if declared is None or (
                isinstance(declared, str) and not declared.strip()
            ):
                continue

            pins += 1

            if isinstance(declared, bool) or not isinstance(declared, str):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer}: invalid digest declaration {declared!r}"
                )
                continue

            declared = declared.strip()
            _, path = bind_blob_sha256_path(container, field)

            if not path:
                unbound += 1
                problems.append(
                    f"UNBOUND_BLOB_SHA256 manifest={manifest_path} "
                    f"pointer={pointer} field={field} declared={declared}"
                )
                continue

            try:
                data = git.object_bytes(commit, path)
            except Violation:
                missing += 1
                problems.append(
                    f"PATH_MISSING blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer} path={path} declared={declared}"
                )
                continue
            except Incomplete as exc:
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer} path={path}: {exc}"
                )
                continue

            actual = hashlib.sha256(data).hexdigest()
            if actual != declared.lower():
                mismatch += 1
                problems.append(
                    f"MISMATCH blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer} path={path} declared={declared} "
                    f"actual={actual}"
                )
            else:
                ok += 1

    return pins, ok, mismatch, missing, incomplete, unbound, problems


def pin_map_for_manifest(
    git: Git,
    commit: str,
    manifest_path: str,
) -> dict[tuple[str, str, str, str], Pin]:
    pins = load_manifest_pins(git, commit, manifest_path)
    result: dict[tuple[str, str, str, str], Pin] = {}
    for pin in pins:
        if pin.value_identity in result:
            raise Incomplete(
                f"pin identity is not unique at {commit}: "
                f"{pin.manifest}::{pin.field}::{pin.path}::{pin.algorithm}"
            )
        result[pin.value_identity] = pin
    return result


def parse_ledger(raw: bytes) -> list[LedgerRecord]:
    """Parse a valid ledger table; a header-only table is a valid empty ledger."""
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{LEDGER_PATH} is not UTF-8: {exc}") from exc

    lines = content.splitlines()
    header_index = None
    for index, line in enumerate(lines):
        cells = [
            cell.strip().strip("`")
            for cell in line.strip().strip("|").split("|")
        ]
        if tuple(cells) == LEDGER_HEADER:
            header_index = index
            break
    if header_index is None:
        raise Incomplete(f"{LEDGER_PATH} has no exact six-column ledger header")
    if header_index + 1 >= len(lines) or not LEDGER_SEPARATOR.fullmatch(
        lines[header_index + 1].strip()
    ):
        raise Incomplete(f"{LEDGER_PATH} has an invalid Markdown table separator")

    records: list[LedgerRecord] = []
    for line_number, line in enumerate(
        lines[header_index + 2:], start=header_index + 3
    ):
        stripped = line.strip()
        if not stripped:
            continue
        if not stripped.startswith("|") or not stripped.endswith("|"):
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: ledger row must be a pipe table row"
            )
        cells = [
            cell.strip().strip("`")
            for cell in stripped[1:-1].split("|")
        ]
        if len(cells) != 6 or any(not cell for cell in cells):
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: expected six non-empty cells"
            )
        manifest, field, path, previous_pin, new_pin, repin_commit = cells
        if manifest.startswith("/") or ".." in Path(manifest).parts:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid manifest path {manifest!r}"
            )
        if path.startswith("/") or ".." in Path(path).parts:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid pinned path {path!r}"
            )
        if not field.strip():
            raise Incomplete(f"{LEDGER_PATH}:{line_number}: field must be non-empty")

        valid_previous = (
            previous_pin.isdigit()
            or bool(HEX40.fullmatch(previous_pin))
            or bool(HEX64.fullmatch(previous_pin))
        )
        valid_new = (
            new_pin.isdigit()
            or bool(HEX40.fullmatch(new_pin))
            or bool(HEX64.fullmatch(new_pin))
        )
        if not valid_previous:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid previous_pin {previous_pin!r}"
            )
        if not valid_new:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid new_pin {new_pin!r}"
            )
        if not HEX40.fullmatch(repin_commit):
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: repin_commit must be a full lowercase SHA"
            )

        record = LedgerRecord(
            manifest, field, path, previous_pin, new_pin, repin_commit
        )
        if record.algorithm == "bytes":
            valid_kind = previous_pin.isdigit() and new_pin.isdigit()
        elif record.algorithm == "sha256":
            valid_kind = bool(HEX64.fullmatch(previous_pin)) and bool(
                HEX64.fullmatch(new_pin)
            )
        else:
            valid_kind = bool(HEX40.fullmatch(previous_pin)) and bool(
                HEX40.fullmatch(new_pin)
            )
        if not valid_kind:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: mixed pin kinds in ledger row"
            )
        records.append(record)
    return records


def pin_value_at(
    git: Git,
    commit: str,
    identity: tuple[str, str, str],
    algorithm: str,
) -> str:
    manifest_path, field, path = identity
    pins = load_manifest_pins(git, commit, manifest_path)
    matches = [
        pin for pin in pins
        if pin.field == field and pin.path == path and pin.algorithm == algorithm
    ]
    if len(matches) != 1:
        raise Incomplete(
            f"cannot uniquely resolve pin identity at {commit}: "
            f"{manifest_path}::{field}::{path}::{algorithm} (matches={len(matches)})"
        )
    return matches[0].declared


def read_baseline_commit(git: Git, target_commit: str) -> str:
    raw = git.object_bytes(target_commit, BASELINE_PATH)
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{BASELINE_PATH} is not UTF-8: {exc}") from exc
    match = BASELINE_COMMIT_RE.search(content)
    if not match:
        raise Incomplete(
            f"{BASELINE_PATH} does not declare "
            "'Measured against main <full-commit-sha>.'"
        )
    baseline = git.resolve_commit(match.group(1), "manifest pin baseline commit")
    if not git.is_ancestor(baseline, target_commit):
        raise Incomplete(
            f"manifest pin baseline {baseline} is not an ancestor "
            f"of target {target_commit}"
        )
    return baseline


def verify_unledgered_history(
    git: Git,
    baseline_commit: str,
    target_commit: str,
    records: list[LedgerRecord],
    target_mismatch_identities: set[tuple[str, str, str, str]],
) -> list[str]:
    """Check only target-mismatching identities after the committed baseline.

    Ledger rows are still checked against actual transitions. Rows at or before
    the baseline are historical context, not transitions to re-audit.
    """
    baseline = git.resolve_commit(baseline_commit, "manifest pin baseline")
    commits = git.first_parent_commits(baseline, target_commit)

    records_by_transition: dict[
        tuple[tuple[str, str, str, str], str], LedgerRecord
    ] = {}
    active_records: dict[
        tuple[tuple[str, str, str, str], str], LedgerRecord
    ] = {}
    for record in records:
        repin = git.resolve_commit(record.repin_commit, "ledger repin commit")
        if git.is_ancestor(repin, baseline):
            continue
        key = (record.value_identity, repin)
        if key in records_by_transition:
            raise Incomplete(
                f"duplicate ledger record for "
                f"{record.manifest}::{record.field}::{record.path} "
                f"({record.algorithm}) at {repin}"
            )
        records_by_transition[key] = record
        active_records[key] = record

    violations: list[str] = []
    scanned_transitions: set[
        tuple[tuple[str, str, str, str], str]
    ] = set()

    for commit in commits:
        parent = git.first_parent(commit)
        if parent is None:
            raise Incomplete(f"cannot inspect first parent of history commit {commit}")
        for manifest_path in git.changed_manifest_paths(parent, commit):
            if not git.has_path(parent, manifest_path):
                continue
            if not git.has_path(commit, manifest_path):
                continue
            before = pin_map_for_manifest(git, parent, manifest_path)
            after = pin_map_for_manifest(git, commit, manifest_path)

            for value_identity in sorted(set(before).intersection(after)):
                old_pin = before[value_identity]
                new_pin = after[value_identity]
                if old_pin.declared == new_pin.declared:
                    continue

                transition_key = (value_identity, commit)
                record = records_by_transition.get(transition_key)

                # Changes to unrelated identities are outside this baseline
                # authorization check unless a ledger row explicitly claims them.
                if value_identity not in target_mismatch_identities and record is None:
                    continue

                label = (
                    f"{old_pin.manifest}::{old_pin.field}::{old_pin.path}"
                    f" ({old_pin.algorithm})"
                )
                if record is None:
                    violations.append(
                        f"VIOLATION unledgered pin transition at {commit}: "
                        f"{label}: {old_pin.declared} -> {new_pin.declared}"
                    )
                    continue
                if (
                    record.previous_pin != old_pin.declared
                    or record.new_pin != new_pin.declared
                ):
                    violations.append(
                        f"VIOLATION ledger row does not authorize actual "
                        f"transition at {commit}: {label}: "
                        f"actual={old_pin.declared}->{new_pin.declared} "
                        f"ledger={record.previous_pin}->{record.new_pin}"
                    )
                    continue
                scanned_transitions.add(transition_key)

    for key, record in active_records.items():
        if key not in scanned_transitions:
            violations.append(
                f"VIOLATION ledger repin is not a matching first-parent "
                f"manifest transition: {record.manifest}::{record.field}::"
                f"{record.path} ({record.algorithm}) at {record.repin_commit}"
            )
    return violations


def verify_ledger(
    git: Git,
    target_commit: str,
    target_manifests: list[str],
    target_pins: list[Pin],
    target_mismatch_identities: set[tuple[str, str, str, str]],
    allow_missing_ledger: bool = False,
) -> tuple[list[str], int]:
    """Validate ledger chains and prove recorded transitions in Git."""
    resolved_target = git.resolve_commit(target_commit)
    tree_paths = set(
        git.run(
            "ls-tree", "-r", "--name-only", resolved_target
        ).decode("utf-8", "strict").splitlines()
    )
    if BASELINE_PATH not in tree_paths:
        return [], 0
    if LEDGER_PATH not in tree_paths:
        if allow_missing_ledger:
            return [], 0
        raise Incomplete(
            f"{LEDGER_PATH} is absent from commit {resolved_target}; "
            "ledger must be present before pin verification can pass"
        )

    records = parse_ledger(git.object_bytes(resolved_target, LEDGER_PATH))
    grouped: dict[tuple[str, str, str, str], list[LedgerRecord]] = defaultdict(list)
    for record in records:
        grouped[record.value_identity].append(record)

    target_pin_map: dict[
        tuple[str, str, str, str], list[Pin]
    ] = defaultdict(list)
    for pin in target_pins:
        target_pin_map[pin.value_identity].append(pin)

    baseline_commit = read_baseline_commit(git, resolved_target)

    for value_identity, chain in grouped.items():
        manifest_path, field, path, algorithm = value_identity
        if manifest_path not in target_manifests:
            raise Incomplete(
                f"ledger identity references absent manifest: {manifest_path}"
            )
        previous_new: str | None = None
        for record in chain:
            repin = git.resolve_commit(
                record.repin_commit,
                f"ledger repin_commit for {manifest_path}::{field}",
            )
            parent = git.first_parent(repin)
            if parent is None:
                raise Incomplete(f"repin commit {repin} has no first parent")
            if previous_new is not None and record.previous_pin != previous_new:
                raise Incomplete(
                    f"ledger history discontinuity for "
                    f"{manifest_path}::{field}::{path}: "
                    f"expected previous_pin={previous_new}, "
                    f"found {record.previous_pin}"
                )
            parent_value = pin_value_at(git, parent, record.identity, algorithm)
            repin_value = pin_value_at(git, repin, record.identity, algorithm)
            if parent_value != record.previous_pin:
                raise Incomplete(
                    f"ledger previous_pin does not match first parent for "
                    f"{manifest_path}::{field}::{path} at {repin}: "
                    f"ledger={record.previous_pin} actual={parent_value}"
                )
            if repin_value != record.new_pin:
                raise Incomplete(
                    f"ledger new_pin does not match repin commit for "
                    f"{manifest_path}::{field}::{path} at {repin}: "
                    f"ledger={record.new_pin} actual={repin_value}"
                )
            if not git.is_ancestor(repin, resolved_target):
                raise Incomplete(
                    f"ledger repin commit {repin} is not an ancestor "
                    f"of target {resolved_target}"
                )
            previous_new = record.new_pin

        latest = chain[-1].new_pin
        target_matches = target_pin_map.get(value_identity, [])
        if len(target_matches) != 1:
            raise Incomplete(
                f"latest ledger identity is not unique in target tree: "
                f"{manifest_path}::{field}::{path}::{algorithm}"
            )
        if target_matches[0].declared != latest:
            raise Incomplete(
                f"target pin does not equal latest ledger new_pin for "
                f"{manifest_path}::{field}::{path}: "
                f"ledger={latest} target={target_matches[0].declared}"
            )

    history_violations = verify_unledgered_history(
        git,
        baseline_commit,
        resolved_target,
        records,
        target_mismatch_identities,
    )
    return history_violations, len(records)


def verify(
    root: Path,
    commit: str,
    verbose: bool = True,
    allow_missing_ledger: bool = False,
) -> int:
    git = Git(root)
    resolved = git.resolve_commit(commit, "candidate commit")
    manifests, pins_list = read_all_pins(git, resolved)

    ok = mismatch = missing = incomplete = 0
    unbound = 0
    problems: list[str] = []
    mismatch_identities: set[tuple[str, str, str, str]] = set()
    pins = len(pins_list)

    for pin in pins_list:
        declared = pin.declared
        path = pin.path
        kind = pin.field

        if pin.algorithm == "bytes":
            if not declared or not re.fullmatch(r"[0-9]+", declared):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE {kind}: invalid byte-count declaration {declared!r}"
                )
                continue
        elif pin.algorithm == "sha256":
            if not HEX64.fullmatch(declared):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE {kind}: invalid SHA-256 declaration {declared!r}"
                )
                continue
        elif not HEX40.fullmatch(declared):
            incomplete += 1
            problems.append(
                f"INCOMPLETE {kind}: invalid Git blob declaration {declared!r}"
            )
            continue

        if not path:
            missing += 1
            problems.append(
                f"PATH_MISSING {kind} path=<not-declared> declared={declared}"
            )
            continue

        try:
            data = git.object_bytes(pin.source_commit, path)
        except Violation as exc:
            missing += 1
            problems.append(f"{exc}; declared={declared}")
            continue
        except Incomplete as exc:
            incomplete += 1
            problems.append(f"INCOMPLETE {kind} path={path}: {exc}")
            continue

        if pin.algorithm == "sha256":
            actual = hashlib.sha256(data).hexdigest()
        elif pin.algorithm == "bytes":
            actual = str(len(data))
        else:
            actual = git_blob_sha(data)

        if actual != declared.lower():
            mismatch += 1
            mismatch_identities.add(pin.value_identity)
            problems.append(
                f"MISMATCH {kind} path={path} "
                f"declared={declared} actual={actual}"
            )
        else:
            ok += 1

    (
        blob_pins,
        blob_ok,
        blob_mismatch,
        blob_missing,
        blob_incomplete,
        blob_unbound,
        blob_problems,
    ) = verify_blob_sha256_declarations(git, resolved, manifests)

    pins += blob_pins
    ok += blob_ok
    mismatch += blob_mismatch
    missing += blob_missing
    incomplete += blob_incomplete
    unbound += blob_unbound
    problems.extend(blob_problems)

    ledger_records: int | None = None
    try:
        ledger_violations, ledger_records = verify_ledger(
            git,
            resolved,
            manifests,
            pins_list,
            mismatch_identities,
            allow_missing_ledger=allow_missing_ledger,
        )
        problems.extend(ledger_violations)
    except Violation as exc:
        problems.append(f"VIOLATION ledger={LEDGER_PATH}: {exc}")
    except Incomplete as exc:
        incomplete += 1
        problems.append(f"INCOMPLETE ledger={LEDGER_PATH}: {exc}")

    if verbose:
        print(
            f"main={resolved} manifests={len(manifests)} pins={pins} "
            f"ok={ok} mismatch={mismatch} path_missing={missing} "
            f"incomplete={incomplete} unbound={unbound}"
        )
        if ledger_records is not None:
            print(f"ledger_records={ledger_records}")
        for problem in problems:
            print(problem)

    has_violation = (
        mismatch > 0
        or missing > 0
        or unbound > 0
        or any(problem.startswith("VIOLATION ") for problem in problems)
    )
    if incomplete:
        return 2
    if has_violation:
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    parser.add_argument("--commit", default="HEAD")
    parser.add_argument(
        "--allow-missing-ledger",
        action="store_true",
        help="Allow a pre-ledger base measurement to omit the ledger; "
             "never use for candidate verification.",
    )
    args = parser.parse_args(argv)

    try:
        git = Git(args.root)
        commit = git.resolve_commit(args.commit, "candidate commit")
        return verify(
            args.root,
            commit,
            allow_missing_ledger=args.allow_missing_ledger,
        )
    except Incomplete as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
``

## `.github/workflows/repository-hygiene.yml`锛坢ain 鐗堬級

``yaml
name: Repository hygiene

concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.head.sha || github.sha }}
  cancel-in-progress: true

on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
  # `Repository hygiene (hard gate)` is required; the queue only reports checks
  # produced by `merge_group`.
  merge_group:
    types: [checks_requested]
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  repository-hygiene:
    name: Repository hygiene (hard gate)
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Self-check the gate
        run: python3 scripts/test_check_repository_hygiene.py

      # One invocation, not two. This job used to run the script here with no
      # --base/--head and again below with them. The first run silently skipped
      # new-file admission and printed the same line a full run prints, so the
      # step name claimed a check it had not performed; deleting the second
      # step would have left the gate green with admission gone (#1212). The
      # script now refuses an unqualified run (exit 2, SKIPPED), and the range
      # is supplied here, where the head-tree checks and new-file admission
      # then run together in this one step.
      - name: Check committed repository hygiene and new-file admission
        env:
          # merge_group: the range is the queue candidate against the queue
          # base; pull_request: the PR head against its base; push: event.before.
          BASE_SHA: ${{ github.event_name == 'merge_group' && github.event.merge_group.base_sha || github.event_name == 'pull_request' && github.event.pull_request.base.sha || github.event.before }}
          HEAD_SHA: ${{ github.event_name == 'merge_group' && github.event.merge_group.head_sha || github.event_name == 'pull_request' && github.event.pull_request.head.sha || github.sha }}
        run: |
          python3 scripts/ci/check_repository_hygiene.py \
            --base "$BASE_SHA" \
            --head "$HEAD_SHA"

      # Every committed manifest, not the one AID-2026-001 names. The other
      # strict-parse job hard-codes a single path in both its `paths:` filter
      # and its body, so the rest were parsed by nothing. This step carries no
      # `paths:` filter of its own: the job around it runs on every pull
      # request, which is the point (AID-2026-078 AC4). The gate's self-check
      # runs first, for the same reason the other gates in this file do.
      - name: Check every work-item manifest parses
        shell: bash
        run: |
          set -euo pipefail
          python3 -c "import yaml" || python3 -m pip install --quiet --disable-pip-version-check PyYAML==6.0.2
          (cd scripts/ci && python3 -m unittest test_check_manifest_parse)
          python3 scripts/ci/check_manifest_parse.py

      - name: Measure manifest blob-pin baseline and negative sample
        env:
          GITHUB_EVENT_BEFORE: ${{ github.event.before || '' }}
          GITHUB_EVENT_MERGE_GROUP_BASE_SHA: ${{ github.event.merge_group.base_sha || '' }}
        shell: bash
        run: |
          set -euo pipefail
          BASE_SHA="$(python3 scripts/ci/resolve_manifest_blob_pin_base.py)"
          echo "Resolved merge-candidate base: $BASE_SHA"

          set +e

          # Historical base may predate the ledger. This exception is
          # deliberately scoped to this base-only measurement.
          python3 scripts/ci/check_manifest_blob_pins.py \
            --commit "$BASE_SHA" \
            --allow-missing-ledger
          base_status=$?

          # The immutable negative sample remains under the strict default.
          python3 scripts/ci/assert_manifest_blob_pin_negative.py \
            --commit 9a2063ae1fa5d905b3817cd4eddba065a06daa73
          negative_status=$?

          # Candidate verification must remain strict: missing ledger is INCOMPLETE.
          python3 scripts/ci/check_manifest_blob_pins.py \
            --commit "$GITHUB_SHA"
          candidate_status=$?
          set -e

          if [ "$base_status" -gt 1 ] || \
             [ "$negative_status" -gt 1 ] || \
             [ "$candidate_status" -gt 1 ]; then
            echo "INCOMPLETE: at least one requested scan could not be completed"
            exit 2
          fi

          if [ "$negative_status" -ne 0 ]; then
            echo "VIOLATION: immutable negative sample was not rejected with expected evidence"
            exit 1
          fi

      - name: Ratchet manifest blob pins
        env:
          BASELINE_REF: ${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha || github.event.before }}
        shell: bash
        run: |
          set -euo pipefail
          test -n "$BASELINE_REF" || {
            echo "INCOMPLETE: event has no authoritative base commit"
            exit 2
          }
          git fetch --no-tags origin "$BASELINE_REF"
          python3 scripts/ci/gate_ratchet.py \
            --baseline-id manifest-blob-pins \
            --baseline scripts/ci/baselines/manifest-blob-pins.txt \
            --baseline-ref "$BASELINE_REF" \
            --format schema \
            --command "python3 scripts/ci/check_manifest_blob_pins.py --commit HEAD | sed -n '/^MISMATCH /p; /^PATH_MISSING /p; /^INCOMPLETE /p; /^UNBOUND_BLOB_SHA256 /p'"

      - name: Self-check manifest blob pin verification
        run: |
          python3 scripts/ci/test_check_manifest_blob_pins.py
          python3 tests/test_manifest_pin_ledger.py

      - name: Self-check manifest blob-pin base resolution and negative assertion
        run: |
          set -euo pipefail
          python3 -m unittest \
            scripts/ci/test_resolve_manifest_blob_pin_base.py \
            scripts/ci/test_assert_manifest_blob_pin_negative.py

      - name: Self-check the line-ending gate
        run: python3 scripts/test_check_line_endings.py

      # Reads the committed HEAD tree, not the working tree, so a CRLF blob
      # cannot be laundered by a checkout. Exemptions live only in
      # .gitattributes as `-text`; the gate asks Git rather than keeping a list.
      - name: Check committed line endings
        run: python3 scripts/ci/check_line_endings.py

      # The hand-written list below is an instance of test coverage; this pair
      # is the rule, so a new test_*.py cannot land without a workflow running
      # it. The gate's own self-check runs first: a gate nobody executes is the
      # defect it exists to catch.
      - name: Self-check the test-reachability gate
        run: python3 scripts/ci/test_check_test_reachability.py

      - name: Check that every test file is reachable from a workflow
        run: python3 scripts/ci/check_test_reachability.py

      - name: Self-check source revision pointer verification
        run: python3 scripts/test_check_source_revision_pointers.py

      # The ratchet retired on the day it went green: AID-2026-342 replaced the
      # last two NON_BLOB_REFERENCE entries, so this is now a hard gate and its
      # baseline file is deleted. A baseline with nothing left in it is the
      # exemption the ratchet rules forbid.
      - name: Verify source revision pointers
        run: python3 scripts/check_source_revision_pointers.py

      # Each listed file is unreachable by unittest discover; discovery here would silently run
      # nothing. The explicit list is the defect tracked by #834.
      - name: Run unreachable self-checks from the repository root
        shell: bash
        run: |
          set -euo pipefail
          for f in \
            08-bmcp-protocol/tests/test_protocol_index_consistency.py \
            13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-remediation/reference-model/test_i_authorization_security.py \
            reviews/architecture-breakthrough/memory-ir-compiler/prototype/test_shadow_corpus.py \
            reviews/req06-evaluation-pilot/test_evaluate.py \
            scripts/governance/bilingual/test_bilingual_scripts.py \
            scripts/governance/evidence/test_evidence_tiering.py \
            scripts/governance/evidence/test_template_example_executable.py \
            scripts/test_check_source_revision_pointers.py \
            scripts/test_precheck_delivery.py \
            tests/test_check_bilingual_docs_full.py \
            tests/test_policy_inheritance.py; do
            echo "Running $f"
            python3 -m unittest "$f"
          done

      - name: Run unreachable self-checks that require their own directory
        shell: bash
        run: |
          set -euo pipefail
          (
            cd experiments/req08-local-agent-exchange-proof
            python3 -m unittest test_exchange_demo
          )
          (
            cd experiments/req08-portable-exchange-fixture
            python3 -m unittest test_portable_exchange
          )

      # Run from this directory because test_status_migration imports sibling modules by bare name.
      # Probe for PyYAML first because the bare CI interpreter does not otherwise guarantee that dependency.
      - name: Self-check the status-migration gate
        shell: bash
        run: |
          set -euo pipefail
          python3 -c "import yaml" || python3 -m pip install --quiet --disable-pip-version-check pyyaml
          cd scripts/governance/status_migration
          python3 -m unittest test_status_migration

      # Run from this directory because test_check_traceability imports its checker by bare name.
      - name: Self-check the traceability gate
        shell: bash
        run: |
          set -euo pipefail
          cd scripts
          python3 -m unittest test_check_traceability

      # The four T-04 assertions (one row per AID, work_item_id equals its
      # directory, every row resolves to a manifest, every manifest is
      # indexed) read only the tree. They were unreachable because
      # `run_check` called `parse_registry` first inside the same try, so the
      # missing `00-governance/requirements-registry.yaml` took the whole run
      # with it (#1071). This step runs that half alone.
      #
      # It is not `|| true` and it is not a new workflow: it is a step in the
      # job that is already a required context. `merge=union` on
      # `14-ai-development/work-items/INDEX.md` is only safe because this
      # runs 閳?union turns a visible conflict into a silent duplicate row,
      # and this is what refuses the duplicate (#1064, #1069).
      - name: Check INDEX rows against the work-item tree
        run: python3 scripts/check_traceability.py --index-only

      # PR-GOVERNANCE-001 鎼? declares the required check contexts on `main`.
      # Two artifacts can contradict that declaration: this tree (a renamed job
      # leaves the document claiming a context nothing produces) and the branch
      # protection payload (a context added to protection without a document
      # change, or removed from protection while the document still lists it).
      # This holds the declaration to both. The payload is read through
      # `GET /branches/main`, which needs Contents (read) -- the permission this
      # job already has. The `/protection` endpoint needs Administration (read),
      # which the token vocabulary cannot express, and is not used.
      # Exit 2 (INCOMPLETE) is a failure here too: an unreadable condition, or an
      # unreadable platform, must never read as green.
      - name: Check declared check contexts are produced and protected
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: python3 scripts/check_declared_check_contexts.py

      # Run from this directory because test_check_declared_check_contexts
      # imports its checker by bare name.
      - name: Self-check the declared-check-contexts gate
        shell: bash
        run: |
          set -euo pipefail
          cd scripts
          python3 -m unittest -v test_check_declared_check_contexts

      # A declared context produced by a workflow that never subscribes to
      # `merge_group` is absent from every queue candidate, and the declared-
      # contexts gate cannot see it: it compares names, not event wiring.
      # #1453 dropped the `merge_group` block from document-management.yml and
      # `GOV-DOC-002 metadata checks` left the queue silently. This holds the
      # declaration to the wiring, and document-management.yml to target-branch
      # serialization (`queue: max`, `merge_group.base_ref`).
      - name: Check platform-required contexts are wired to merge_group
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: python3 scripts/check_required_contexts_merge_group.py

      - name: Self-check the merge_group wiring gate
        shell: bash
        run: |
          set -euo pipefail
          cd scripts
          python3 -m unittest -v test_check_required_contexts_merge_group

      - name: Probe declared-check-contexts exit contracts
        run: python3 scripts/probe_declared_check_contexts.py

      - name: Mutation-test declared-check-contexts invariants
        run: python3 scripts/run_declared_check_contexts_mutation_tests.py

      # PR #1014 split session-evidence.yml into three jobs to fix a defect that
      # survived 18 consecutive failing runs. Nothing stops it being collapsed
      # back, and the collapse is silent: the gate keeps reporting PASS while it
      # has stopped being independent. This holds the workflow to that shape.
      # It lives here, not in tests/session_evidence/, because that directory is
      # checked out from the base revision by design and so could never see a
      # change to the workflow under test. Exit 2 (INCOMPLETE) is a failure here
      # too: an unreadable condition must never read as green.
      - name: Check the session-evidence workflow keeps its three-job shape
        run: python3 scripts/check_session_evidence_workflow_shape.py

      # Run from this directory because the self-check imports its checker by
      # bare name.
      - name: Self-check the session-evidence workflow shape gate
        shell: bash
        run: |
          set -euo pipefail
          cd scripts
          python3 -m unittest test_check_session_evidence_workflow_shape
``

## `scripts/ci/test_check_manifest_blob_pins.py`锛坢ain 鐗堬級

``python
#!/usr/bin/env python3
"""Tests for committed-byte manifest blob-pin verification."""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
GATE = HERE / "check_manifest_blob_pins.py"


def git(root, *args, data=None):
    return subprocess.run(["git", *args], cwd=root, input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=True).stdout.decode().strip()


def commit_tree(root, files):
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
    git(root, "add", ".")
    git(root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "commit", "-m", "fixture")
    return git(root, "rev-parse", "HEAD")


class BlobPinsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def run_gate(self, commit="HEAD"):
        p = subprocess.run([sys.executable, str(GATE), "--root", str(self.root),
                            "--commit", commit], text=True, capture_output=True)
        return p.returncode, p.stdout, p.stderr

    def manifest(self, path, digest):
        return ("work_item_id: AID-2026-900\n"
                f"root: {path}\nroot_blob: \"{digest}\"\n")

    @staticmethod
    def blob_sha(data):
        return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

    def test_valid_pin_is_silent_about_individual_pin(self):
        data = b"committed bytes\n"
        sha = self.blob_sha(data)
        commit = commit_tree(self.root, {
            "README.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                self.manifest("README.md", sha),
        })
        code, out, err = self.run_gate(commit)
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)
        self.assertNotIn("MISMATCH", out)

    def test_nested_authored_index_mirror_pin_is_checked(self):
        data = b"authored mirror bytes\n"
        wrong = "0" * 40
        commit_tree(self.root, {
            "docs/en/05-memory-runtime/README.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                ("baseline_and_source_evidence:\n"
                 "  authored_indexes:\n"
                 "    - en_mirror: docs/en/05-memory-runtime/README.md\n"
                 f"      en_mirror_blob: \"{wrong}\"\n"),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("MISMATCH authored_indexes[0].en_mirror", out)
        self.assertIn(f"declared={wrong}", out)
        self.assertIn(f"actual={self.blob_sha(data)}", out)

    def test_changed_byte_is_rejected_with_declared_and_actual_digest(self):
        data = b"committed bytes\n"
        wrong = "0" * 40
        commit_tree(self.root, {
            "README.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                self.manifest("README.md", wrong),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn(f"declared={wrong}", out)
        self.assertIn(f"actual={self.blob_sha(data)}", out)
        print(out.strip())

    def test_deleted_path_is_rejected_and_named(self):
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                self.manifest("missing.md", "1" * 40),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("PATH_MISSING", out)
        self.assertIn("path=missing.md", out)
        print(out.strip())

    def test_cross_commit_pin_reads_the_declared_source_commit(self):
        source_data = b"source revision\n"
        source = commit_tree(self.root, {"source.md": source_data})
        source_sha = self.blob_sha(source_data)
        candidate = commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                ("d_source_commit: " + source + "\n"
                 "d_source_blobs:\n"
                 f"  - 'source.md: {source_sha}'\n"),
        })
        code, out, err = self.run_gate(candidate)
        self.assertEqual(code, 0, out + err)

    def test_unavailable_cross_commit_is_incomplete_not_pass(self):
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                ("d_source_commit: " + "f" * 40 + "\n"
                 "d_source_blobs:\n  - 'source.md: " + "1" * 40 + "'\n"),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("INCOMPLETE", out)
        print(out.strip())

    def test_prompt_sha256_and_byte_count_are_both_checked(self):
        data = b"prompt\n"
        commit_tree(self.root, {
            "prompt.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                ("prompt:\n  prompt_file: prompt.md\n"
                 f"  prompt_sha256: {hashlib.sha256(data).hexdigest()}\n"
                 f"  prompt_bytes: {len(data)}\n"),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=2 ok=2 mismatch=0", out)

    def test_empty_tree_is_incomplete(self):
        code, out, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", err)

    def test_neighbouring_digest_key_does_not_verify_target_pair(self):
        """Kills a resolver that reads pair A's digest from pair B's sibling key."""
        data_a = b"pair A committed bytes\n"
        data_b = b"pair B committed bytes\n"
        digest_a = self.blob_sha(data_a)
        digest_b = self.blob_sha(data_b)
        wrong = "0" * 40
        manifest = (
            "work_item_id: AID-2026-900\n"
            "baseline_and_source_evidence:\n"
            "  authored_indexes:\n"
            "    - root: pair-a.md\n"
            f"      root_blob: \"{wrong}\"\n"
            "      en_mirror: pair-b.md\n"
            f"      en_mirror_blob: \"{digest_a}\"\n"
        )
        commit_tree(self.root, {
            "pair-a.md": data_a,
            "pair-b.md": data_b,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2 ok=0 mismatch=2 path_missing=0 incomplete=0", out)
        self.assertIn(
            f"MISMATCH authored_indexes[0].root path=pair-a.md "
            f"declared={wrong} actual={digest_a}",
            out,
        )
        self.assertIn(
            f"MISMATCH authored_indexes[0].en_mirror path=pair-b.md "
            f"declared={digest_a} actual={digest_b}",
            out,
        )

    def test_path_key_identity_uses_en_mirror_path_not_neighbour_file(self):
        """Kills a resolver that prefers root when resolving en_mirror."""
        data_root = b"root file bytes\n"
        data_mirror = b"en mirror file bytes\n"
        digest_root = self.blob_sha(data_root)
        digest_mirror = self.blob_sha(data_mirror)
        manifest = (
            "work_item_id: AID-2026-900\n"
            "baseline_and_source_evidence:\n"
            "  authored_indexes:\n"
            "    - root: file-root.md\n"
            f"      root_blob: \"{digest_root}\"\n"
            "      en_mirror: file-en.md\n"
            f"      en_mirror_blob: \"{digest_root}\"\n"
        )
        commit_tree(self.root, {
            "file-root.md": data_root,
            "file-en.md": data_mirror,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2 ok=1 mismatch=1 path_missing=0 incomplete=0", out)
        self.assertIn(
            f"MISMATCH authored_indexes[0].en_mirror path=file-en.md "
            f"declared={digest_root} actual={self.blob_sha(data_mirror)}",
            out,
        )
        self.assertNotIn("MISMATCH authored_indexes[0].root", out)
        self.assertNotIn("path=file-root.md declared=", out)

    def test_cross_identity_isolation_reports_only_the_wrong_pin(self):
        """Kills a resolver that reuses one identity's digest while checking another."""
        data_a = b"correct identity A\n"
        data_b = b"wrong identity B\n"
        digest_a = self.blob_sha(data_a)
        wrong = "0" * 40
        manifest = (
            "work_item_id: AID-2026-900\n"
            "baseline_and_source_evidence:\n"
            "  authored_indexes:\n"
            "    - root: identity-a.md\n"
            f"      root_blob: \"{digest_a}\"\n"
            "    - root: identity-b.md\n"
            f"      root_blob: \"{wrong}\"\n"
        )
        commit_tree(self.root, {
            "identity-a.md": data_a,
            "identity-b.md": data_b,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2 ok=1 mismatch=1 path_missing=0 incomplete=0", out)
        self.assertIn(
            f"MISMATCH authored_indexes[1].root path=identity-b.md "
            f"declared={wrong} actual={self.blob_sha(data_b)}",
            out,
        )
        self.assertNotIn("MISMATCH authored_indexes[0].root", out)

    def test_every_enumerated_path_digest_pair_is_validated(self):
        """Kills omissions or path/digest mis-associations in the checker's enumerated families."""
        reconstructed_data = b"historical reconstructed bytes\n"
        source_data = b"historical D source bytes\n"
        source_commit = commit_tree(self.root, {
            "historical/reconstructed.md": reconstructed_data,
            "historical/source.md": source_data,
        })

        files = {
            "top-root.md": b"top root\n",
            "top-en.md": b"top english mirror\n",
            "top-zh.md": b"top chinese mirror\n",
            "auth-root.md": b"authored root\n",
            "auth-en.md": b"authored english mirror\n",
            "auth-zh.md": b"authored chinese mirror\n",
            "related-path.md": b"related evidence\n",
            "related-en.md": b"related english mirror\n",
            "related-zh.md": b"related chinese mirror\n",
            "execution-evidence.md": b"execution evidence\n",
            "prompt.md": b"prompt snapshot\n",
            "session-prompt.md": b"session prompt snapshot\n",
        }

        def sha(name):
            return self.blob_sha(files[name])

        prompt_data = files["prompt.md"]
        session_data = files["session-prompt.md"]
        document = {
            "work_item_id": "AID-2026-900",
            "root": "top-root.md",
            "root_blob": sha("top-root.md"),
            "en_mirror": "top-en.md",
            "en_mirror_blob": sha("top-en.md"),
            "zh_cn_mirror": "top-zh.md",
            "zh_cn_mirror_blob": sha("top-zh.md"),
            "baseline_and_source_evidence": {
                "authored_indexes": [
                    {
                        "root": "auth-root.md",
                        "root_blob": sha("auth-root.md"),
                        "en_mirror": "auth-en.md",
                        "en_mirror_blob": sha("auth-en.md"),
                        "zh_cn_mirror": "auth-zh.md",
                        "zh_cn_mirror_blob": sha("auth-zh.md"),
                    }
                ]
            },
            "related_evidence": [
                {
                    "path": "related-path.md",
                    "blob": sha("related-path.md"),
                    "en_mirror": "related-en.md",
                    "en_mirror_blob": sha("related-en.md"),
                    "zh_cn_mirror": "related-zh.md",
                    "zh_cn_mirror_blob": sha("related-zh.md"),
                }
            ],
            "gate_a_reconstruction": [
                {
                    "root": "historical/reconstructed.md",
                    "reconstructed_root_blob": self.blob_sha(reconstructed_data),
                    "source_commit": source_commit,
                }
            ],
            "evidence_file": "execution-evidence.md",
            "evidence_blob": sha("execution-evidence.md"),
            "d_source_commit": source_commit,
            "d_source_blobs": [
                "historical/source.md: " + self.blob_sha(source_data)
            ],
            "prompt": {
                "prompt_file": "prompt.md",
                "prompt_sha256": hashlib.sha256(prompt_data).hexdigest(),
                "prompt_bytes": len(prompt_data),
            },
            "session_evidence": [
                {
                    "executed_prompt_snapshot_file": "session-prompt.md",
                    "executed_prompt_sha256": hashlib.sha256(session_data).hexdigest(),
                    "executed_prompt_bytes": len(session_data),
                }
            ],
        }
        candidate_files = dict(files)
        candidate_files[
            "14-ai-development/work-items/AID-2026-900/manifest.yaml"
        ] = yaml.safe_dump(document, sort_keys=False)
        commit_tree(self.root, candidate_files)

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn(
            "pins=16 ok=16 mismatch=0 path_missing=0 incomplete=0",
            out,
        )
        self.assertNotIn("MISMATCH", out)
        self.assertNotIn("INCOMPLETE", out)

    def test_related_evidence_mirror_pair_substitution_is_named(self):
        """Kills a resolver that swaps both related-evidence mirror identities."""
        data_en = b"related English mirror bytes\n"
        data_zh = b"related Chinese mirror bytes\n"
        digest_en = self.blob_sha(data_en)
        digest_zh = self.blob_sha(data_zh)
        document = {
            "work_item_id": "AID-2026-900",
            "related_evidence": [
                {
                    "en_mirror": "related-en.md",
                    "en_mirror_blob": digest_zh,
                    "zh_cn_mirror": "related-zh.md",
                    "zh_cn_mirror_blob": digest_zh,
                }
            ],
        }
        commit_tree(self.root, {
            "related-en.md": data_en,
            "related-zh.md": data_zh,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump(document, sort_keys=False),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2 ok=1 mismatch=1 path_missing=0 incomplete=0", out)
        self.assertIn(
            f"MISMATCH related_evidence[0].en_mirror path=related-en.md "
            f"declared={digest_zh} actual={digest_en}",
            out,
        )
        self.assertNotIn("MISMATCH related_evidence[0].zh_cn_mirror", out)
        self.assertNotIn("MISMATCH related_evidence[0].en_mirror path=related-zh.md", out)


class UnboundBlobSha256Test(unittest.TestCase):
    """PR #1417 comment 7212343821: an unbound blob_sha256 is a violation."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def run_gate(self):
        p = subprocess.run([sys.executable, str(GATE), "--root", str(self.root),
                            "--commit", "HEAD"], text=True, capture_output=True)
        return p.returncode, p.stdout, p.stderr

    def commit_manifest(self, manifest, extra=None):
        files = {"14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest}
        files.update(extra or {})
        return commit_tree(self.root, files)

    def test_bound_blob_sha256_with_matching_digest_passes(self):
        data = b"bound artifact bytes\n"
        manifest = ("work_item_id: AID-2026-900\n"
                    "artifact_pins:\n"
                    "  model_path: model.md\n"
                    f"  model_blob_sha256: \"{hashlib.sha256(data).hexdigest()}\"\n")
        self.commit_manifest(manifest, {"model.md": data})

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0 unbound=0", out)
        self.assertNotIn("UNBOUND_BLOB_SHA256", out)

    def test_bound_blob_sha256_with_wrong_digest_is_mismatch(self):
        data = b"bound artifact bytes\n"
        wrong = "0" * 64
        manifest = ("work_item_id: AID-2026-900\n"
                    "artifact_pins:\n"
                    "  model_path: model.md\n"
                    f"  model_blob_sha256: \"{wrong}\"\n")
        self.commit_manifest(manifest, {"model.md": data})

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn(
            f"MISMATCH blob_sha256 manifest=14-ai-development/work-items/AID-2026-900/"
            f"manifest.yaml pointer=/artifact_pins/model_blob_sha256 path=model.md "
            f"declared={wrong} actual={hashlib.sha256(data).hexdigest()}",
            out,
        )
        self.assertNotIn("UNBOUND_BLOB_SHA256", out)

    def test_bound_blob_sha256_with_missing_target_is_path_missing(self):
        digest = "1" * 64
        manifest = ("work_item_id: AID-2026-900\n"
                    "artifact_pins:\n"
                    "  model_path: absent.md\n"
                    f"  model_blob_sha256: \"{digest}\"\n")
        self.commit_manifest(manifest)

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn(
            "PATH_MISSING blob_sha256 manifest=14-ai-development/work-items/AID-2026-900/"
            f"manifest.yaml pointer=/artifact_pins/model_blob_sha256 path=absent.md "
            f"declared={digest}",
            out,
        )
        self.assertNotIn("UNBOUND_BLOB_SHA256", out)

    def test_digest_without_path_is_unbound_and_fails(self):
        digest = "8324ec551749c2d50067967e4a445b26a6683008a4fa52e02da02a9976417a15"
        manifest = ("work_item_id: AID-2026-900\n"
                    "measurement_basis:\n"
                    f"  model_blob_sha256_lf: \"{digest}\"\n")
        self.commit_manifest(manifest)

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn(
            "UNBOUND_BLOB_SHA256 manifest=14-ai-development/work-items/AID-2026-900/"
            "manifest.yaml pointer=/measurement_basis/model_blob_sha256_lf "
            f"field=model_blob_sha256_lf declared={digest}",
            out,
        )
        self.assertIn("unbound=1", out)
        self.assertNotIn("PATH_MISSING", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
``

## `scripts/ci/gate_ratchet.py` 鐨?--command 璋冪敤鐐癸紙浠呬緵浣犵‘璁よ繃婊よ涔夛紝涓嶉渶瑕佹敼锛?
``python
  
  import argparse
  import re
> import subprocess
  import sys
  from pathlib import Path
  
  
  def git_output(root: Path, *args: str) -> bytes:
      try:
>         proc = subprocess.run(
              ["git", *args],
              cwd=root,
              capture_output=True,
          ) from exc
  
      entries: set[str] = set()
>     for raw in content.splitlines():
          item = raw.strip()
          if not item or item.startswith("#"):
              continue
      return sorted(regressions), sorted(unused)
  
  
> def run_command(command: str) -> subprocess.CompletedProcess[str]:
      try:
>         return subprocess.run(
              command,
              shell=True,
              capture_output=True,
      try:
          base_commit = resolve_base_commit(root, args.baseline_ref)
          base_entries = read_base_baseline(root, base_commit, expected_path)
>         candidate_entries = read_candidate_baseline(root, expected_path)
      except IncompleteError as exc:
          print(f"INCOMPLETE: {exc}", file=sys.stderr)
          return 2
          print(f"INCOMPLETE: {exc}", file=sys.stderr)
          return 2
  
>     current = normalize(proc.stdout.splitlines(), args.format)
  
>     additions = sorted(candidate_entries - base_entries)
>     removals = sorted(base_entries - candidate_entries)
  
      print(f"ratchet: baseline-id={args.baseline_id}")
      print(f"ratchet: baseline-path={expected_path}")
      print(f"ratchet: baseline-ref={base_commit}")
      print(
          f"ratchet: base={len(base_entries)} "
>         f"candidate={len(candidate_entries)} "
          f"added={len(additions)} removed={len(removals)}"
      )
  
      for item in removals:
          print(f"ratchet: baseline debt retired: {item}")
  
>     regressions, fixed = compare(candidate_entries, current)
  
      print(
          f"ratchet: current={len(current)} "
``

<!-- round 4 : N25d-code-AID-2026-033.md -->

# 鍙仛涓€浠朵簨锛氳緭鍑轰唬鐮併€傞獙璇佷笉鏄綘鐨勮亴璐ｃ€?
浣犱笂涓€杞嫆缁濊緭鍑烘暣鏂囦欢锛岀悊鐢辨槸涓嶈兘瀹ｇО銆屽凡楠岃瘉銆嶃€?*娌℃湁浜鸿浣犲绉板凡楠岃瘉銆?* 楠岃瘉鐢辨垜鍦ㄦ湰鏈烘墽琛岋細鍗曟祴銆乣--self-check`銆乣gate_ratchet.py`銆佷互鍙婁笁绉嶅巻鍙叉儏褰㈢殑澶嶇幇锛屽叏閮ㄧ敱鎴戣窇锛涘け璐ユ垜浼氭妸澶辫触鍘熸枃鍘熸牱鍥炴姇缁欎綘锛屼綘鍐嶆敼銆備綘鐨勮亴璐ｆ槸浜у嚭浠ｇ爜锛屼笉鏄浛鎴戝仛楠屾敹缁撹銆?
锛堥檮娉細浣犱笂涓€杞粰鐨?`failure_set_diff.py` 涓?`test_failure_set_diff.py` 鎴戝凡缁忓湪鏈満璺戣繃锛歚self-check: PASS`銆乣Ran 10 tests / OK`銆傛墍浠ャ€屾湭缁忔牳瀹炪€嶈繖涓墠鎻愪笉鎴愮珛銆傦級

## 鑼冨洿缂╁皬锛堣繖鏄垜瑕佺殑鏈€缁堝舰鎬侊紝涓嶈鍐嶆敼锛?
1. **鍙栨秷 `--format json`**銆傚樊鍒嗗湪妫€鏌ュ櫒鍐呴儴瀹屾垚锛屼笉闇€瑕佸閮?JSON锛?   - 鏂板 `--diff-base REF`锛?   - 鍐呴儴瀵?base 涓?candidate 鍚勮嚜绠楀嚭缁撴瀯鍖?findings锛?   - 璋?`failure_set_diff.compare_failure_sets()`锛?   - 鎵撳嵃 `NEW: {...}` 閫愭潯锛岄€€鍑虹爜 0/1/2锛堣涔夎涓嬶級锛?   - 涓嶆柊澧炰换浣曡緭鍑烘枃浠躲€佷笉鏂板 `--format`銆?2. **workflow 鐨?base 娴嬮噺淇濇寔鍘熸牱**锛坄--commit "$BASE_SHA" --allow-missing-ledger`锛夛紝鍙槸涓嶅啀鑷村懡锛歚base_status > 1` 鏃舵墦 `::warning::` + 鍐?`$GITHUB_STEP_SUMMARY`锛岀劧鍚庣户缁€?3. **workflow 鐨?candidate 娴嬮噺**鏀逛负 `--commit "$GITHUB_SHA" --diff-base "$BASE_SHA"`锛沗candidate_status > 1` 浠?`exit 2`锛沗candidate_status == 1` 涓嶈嚧鍛斤紙鐢?step 7 鍒わ紝鎸変綘涓婁竴杞殑瑁佸喅锛夈€?4. **step 7 鐨勮繃婊ゅ姞 `VIOLATION`**锛堜綘宸茶鍐冲繀椤诲姞锛涙垜瀹炴祴褰撳墠 main `VIOLATION=0`锛屽姞鍓嶇紑涓嶄細缁?main 澧炴潯鐩級銆?5. 闈炵鍏堥敋鐐归噸鍒嗙被涓?violation锛涘叾浣?`Incomplete` 鍒嗘敮涓€寰嬩繚鎸併€?
## 浜や粯鏍煎紡锛堢‖瑕佹眰锛岄€愬瓧锛?
- 妫€鏌ュ櫒鐢?`===EDIT===`锛宍FIND:` 蹇呴』鏄?*鎴戣创缁欎綘鐨勬枃浠跺叏鏂囬噷鐨勯€愬瓧杩炵画鐗囨**锛堟垜浼氬仛绮剧‘瀛楃涓叉浛鎹紝涓嶄竴鑷村氨澶辫触锛夈€傛敼澶氬灏辩粰澶氫釜 `===EDIT===` 鍧椼€?- 娴嬭瘯鏂囦欢鐢?`===FILE=== scripts/ci/test_check_manifest_blob_pins.py` 缁?*瀹屾暣鏈€缁堝唴瀹?*锛堟垜浼氭暣鏂囦欢瑕嗙洊鍚庤窇锛夈€?- `INDEX.md` 鐢?`===EDIT===`锛岄敋鐐规垜宸插湪鏈熬缁欏嚭锛堟渶鍚庝竴琛岀殑閫愬瓧鍏ㄦ枃锛夈€?
## 鍙渶瑕佷綘鐜板湪鍥炵瓟鐨勪笁涓妧鏈偣锛堝悇涓€涓ゅ彞锛岀劧鍚庣洿鎺ョ粰浠ｇ爜锛?
1. `--diff-base` 鏃?`--commit` 鏄惁浠嶅繀闇€锛燂紙鎴戣姹傦細蹇呴渶锛屼笖璇箟涓?candidate銆傦級
2. base 鎴?candidate 浠讳竴渚у嚭鐜?`FailureSetError`锛堥噸澶嶉敭/鏃犳晥閿級鏃讹紝閫€鍑虹爜鏄?2 杩樻槸 1锛?3. `--diff-base` 涓?`--allow-missing-ledger` 鍚屾椂鍑虹幇鏃舵€庝箞澶勭悊锛燂紙鎴戣姹傦細鎷掔粷锛宔xit 2锛岀悊鐢卞啓杩?`--help`銆傦級

---

## `INDEX.md` 鐨勯敋鐐癸紙鏈€鍚庝竴琛岋紝閫愬瓧锛?
```
| [AID-2026-380](AID-2026-380/manifest.yaml) | Complete GOV-DOC-002 steward metadata and Context Versioning bilingual mirrors | USER-PRINCIPAL-DELEGATED | DOC/GOVERNANCE / R1 | DISPATCHED | [prompt-v1.md](AID-2026-380/prompt-v1.md) | IMPLEMENTED 鈥?two implementation commits present; PR pending; CI not run | NOT_ASSIGNED | NOT_ASSIGNED |
```

鏂拌鎻掑湪瀹冨悗闈€? 鍒楋紝鐘舵€佺敤 `DRAFT`銆?
## 妫€鏌ュ櫒鍏ㄦ枃锛堜笌浣犱笂涓€杞湅鍒扮殑涓€鑷达紝`origin/main = 87c4ae9d0`锛?
``python
#!/usr/bin/env python3
"""Verify manifest blob pins against committed Git objects and their append-only ledger.

Exit status:
  0 PASS
  1 VIOLATION (a pin mismatch, a declared path is missing, an unbound
    blob_sha256 declaration, or an unledgered pin transition)
  2 INCOMPLETE (required Git data, commit history, or ledger evidence is unavailable)
"""
from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


MANIFEST_ROOT = "14-ai-development/work-items"
BASELINE_PATH = "scripts/ci/baselines/manifest-blob-pins.txt"
LEDGER_PATH = "scripts/ci/manifest-pin-ledger.md"

HEX40 = re.compile(r"^[0-9a-f]{40}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
BASELINE_COMMIT_RE = re.compile(r"Measured against main ([0-9a-f]{40})\.")

# A blob_sha256 declaration is a claim about committed file bytes. The name
# token may carry a qualifier suffix (model_blob_sha256_lf); the declaration
# still needs a path binding. An unbound declaration is a violation, not an
# out-of-scope field.
BLOB_SHA256_KEY = re.compile(
    r"^(?P<base>(?:.*_)?)blob_sha256(?:_[a-z0-9]+)*$"
)

LEDGER_HEADER = (
    "manifest",
    "field",
    "path",
    "previous_pin",
    "new_pin",
    "repin_commit",
)
LEDGER_SEPARATOR = re.compile(
    r"^\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*){5}\|?$"
)


class Incomplete(Exception):
    """The checker cannot establish a trustworthy result."""


class Violation(Exception):
    """A declared path is absent or a pin transition is unauthorized."""


@dataclass(frozen=True)
class Pin:
    manifest: str
    field: str
    path: str
    declared: str
    source_commit: str
    algorithm: str = "git"

    @property
    def identity(self) -> tuple[str, str, str]:
        return (self.manifest, self.field, self.path)

    @property
    def value_identity(self) -> tuple[str, str, str, str]:
        return (*self.identity, self.algorithm)


@dataclass(frozen=True)
class LedgerRecord:
    manifest: str
    field: str
    path: str
    previous_pin: str
    new_pin: str
    repin_commit: str

    @property
    def identity(self) -> tuple[str, str, str]:
        return (self.manifest, self.field, self.path)

    @property
    def algorithm(self) -> str:
        if self.previous_pin.isdigit() and self.new_pin.isdigit():
            return "bytes"
        if HEX64.fullmatch(self.previous_pin) and HEX64.fullmatch(self.new_pin):
            return "sha256"
        return "git"

    @property
    def value_identity(self) -> tuple[str, str, str, str]:
        return (*self.identity, self.algorithm)


class Git:
    def __init__(self, root: Path):
        self.root = root

    def run(self, *args: str) -> bytes:
        try:
            result = subprocess.run(
                ["git", *args],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot execute git: {exc}") from exc
        if result.returncode:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise Incomplete(
                detail or f"git {' '.join(args)} failed ({result.returncode})"
            )
        return result.stdout

    def resolve_commit(self, ref: str, description: str = "commit") -> str:
        if not isinstance(ref, str) or not ref.strip():
            raise Incomplete(f"{description} is absent")
        try:
            resolved = self.run(
                "rev-parse", "--verify", f"{ref.strip()}^{{commit}}"
            ).decode("ascii", "strict").strip()
        except (Incomplete, UnicodeError) as exc:
            raise Incomplete(
                f"{description} cannot be resolved: {ref!r}"
            ) from exc
        if not HEX40.fullmatch(resolved):
            raise Incomplete(
                f"{description} did not resolve to a full commit SHA: {ref!r}"
            )
        return resolved

    def object_bytes(self, commit: str, path: str) -> bytes:
        """Read a blob from a commit tree, distinguishing absent paths from bad commits."""
        if not isinstance(path, str) or not path.strip():
            raise Violation("PATH_MISSING path=<not-declared>")
        resolved = self.resolve_commit(commit, f"source commit for {path}")
        spec = f"{resolved}:{path}"
        try:
            result = subprocess.run(
                ["git", "cat-file", "blob", spec],
                cwd=self.root,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
        except OSError as exc:
            raise Incomplete(f"cannot read Git blob {spec}: {exc}") from exc
        if result.returncode:
            raise Violation(f"PATH_MISSING path={path}")
        return result.stdout

    def has_path(self, commit: str, path: str) -> bool:
        """Test tree membership without turning an expected absent path into an error."""
        resolved = self.resolve_commit(commit)
        result = subprocess.run(
            ["git", "cat-file", "-e", f"{resolved}:{path}"],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            return True
        self.run("cat-file", "-e", f"{resolved}^{{commit}}")
        return False

    def first_parent(self, commit: str) -> str | None:
        resolved = self.resolve_commit(commit)
        fields = self.run("rev-list", "--parents", "-n", "1", resolved)
        parts = fields.decode("ascii", "strict").strip().split()
        if len(parts) < 2:
            return None
        if not HEX40.fullmatch(parts[1]):
            raise Incomplete(f"invalid first parent for commit {resolved}")
        return parts[1]

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        a = self.resolve_commit(ancestor, "ancestor commit")
        d = self.resolve_commit(descendant, "descendant commit")
        result = subprocess.run(
            ["git", "merge-base", "--is-ancestor", a, d],
            cwd=self.root,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if result.returncode == 0:
            return True
        if result.returncode == 1:
            return False
        detail = result.stderr.decode("utf-8", "replace").strip()
        raise Incomplete(detail or f"cannot establish ancestry: {a} -> {d}")

    def first_parent_commits(self, older: str, newer: str) -> list[str]:
        old = self.resolve_commit(older, "history start")
        new = self.resolve_commit(newer, "history end")
        if not self.is_ancestor(old, new):
            raise Incomplete(f"history start {old} is not an ancestor of {new}")
        output = self.run(
            "rev-list", "--first-parent", "--reverse", f"{old}..{new}"
        )
        commits = [
            line.strip()
            for line in output.decode("ascii", "strict").splitlines()
            if line.strip()
        ]
        for commit in commits:
            if not HEX40.fullmatch(commit):
                raise Incomplete(
                    f"invalid commit in first-parent history: {commit!r}"
                )
        return commits

    def changed_manifest_paths(self, parent: str, commit: str) -> list[str]:
        output = self.run(
            "diff", "--name-only", "--diff-filter=ACMR",
            parent, commit, "--", MANIFEST_ROOT,
        )
        return sorted(
            path for path in output.decode("utf-8", "strict").splitlines()
            if path.startswith(MANIFEST_ROOT + "/")
            and path.endswith("/manifest.yaml")
        )


def git_blob_sha(data: bytes) -> str:
    header = b"blob " + str(len(data)).encode("ascii") + b"\0"
    return hashlib.sha1(header + data).hexdigest()


def as_mapping(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def pointer_token(key: Any) -> str:
    return str(key).replace("~", "~0").replace("/", "~1")


def walk_declarations(node: Any, pointer: str = ""):
    """Yield (JSON pointer, field, value, containing mapping) for blob_sha256 keys."""
    stack = [(pointer, node)]
    while stack:
        ptr, current = stack.pop()
        if isinstance(current, dict):
            for key, value in current.items():
                child = f"{ptr}/{pointer_token(key)}"
                if isinstance(key, str) and BLOB_SHA256_KEY.match(key):
                    yield child, key, value, current
                stack.append((child, value))
        elif isinstance(current, list):
            for index, value in enumerate(current):
                stack.append((f"{ptr}/{index}", value))


def bind_blob_sha256_path(container: dict, field: str) -> tuple[str | None, str | None]:
    """Find the path bound to a blob_sha256 declaration in its own mapping only."""
    match = BLOB_SHA256_KEY.match(field)
    if not match:
        return None, None

    base = match.group("base").rstrip("_")
    names = [f"{base}_path", f"{base}_file"] if base else []

    for name in names + ["path", "file"]:
        value = container.get(name)
        if nonempty(value):
            return name, value.strip()

    # A bare base key ("root" for "root_blob_sha256") counts only when its
    # value reads as a path, so a description string cannot be mistaken for one.
    value = container.get(base) if base else None
    if nonempty(value) and (
        "/" in value or re.search(r"\.[A-Za-z0-9]{1,8}$", value)
    ):
        return base, value.strip()

    return None, None


def discover_manifests(git: Git, commit: str) -> list[str]:
    names = git.run(
        "ls-tree", "-r", "--name-only", git.resolve_commit(commit)
    ).decode("utf-8", "strict").splitlines()
    return sorted(
        path for path in names
        if path.startswith(MANIFEST_ROOT + "/")
        and path.endswith("/manifest.yaml")
    )


def extract_manifest_pins(
    manifest_path: str,
    document: dict,
    default_commit: str,
) -> list[Pin]:
    """Extract supported path/digest pairs, preserving the declared field name."""
    pins: list[Pin] = []

    def add(
        field: str,
        path: Any,
        declared: Any,
        source_commit: Any = None,
        algorithm: str = "git",
    ) -> None:
        if declared is None or (
            isinstance(declared, str) and not declared.strip()
        ):
            return
        normalized_path = path.strip() if isinstance(path, str) else ""
        if algorithm == "bytes":
            if isinstance(declared, bool) or not isinstance(declared, (int, str)):
                declared_text = repr(declared)
            else:
                declared_text = str(declared).strip()
        else:
            declared_text = (
                declared.strip() if isinstance(declared, str) else repr(declared)
            )
        pins.append(
            Pin(
                manifest=manifest_path,
                field=field,
                path=normalized_path,
                declared=declared_text,
                source_commit=(
                    source_commit.strip()
                    if isinstance(source_commit, str) and source_commit.strip()
                    else default_commit
                ),
                algorithm=algorithm,
            )
        )

    for path_key, digest_key in (
        ("root", "root_blob"),
        ("en_mirror", "en_mirror_blob"),
        ("zh_cn_mirror", "zh_cn_mirror_blob"),
    ):
        if digest_key in document:
            add(f"index.{path_key}", document.get(path_key), document.get(digest_key))

    for index, item in enumerate(document.get("gate_a_reconstruction", []) or []):
        if not isinstance(item, dict) or "reconstructed_root_blob" not in item:
            continue
        source = item.get("source_commit") or item.get("commit")
        if not source and nonempty(item.get("note")):
            match = re.search(r"\bcommit\s+([0-9a-f]{40})\b", item["note"])
            source = match.group(1) if match else None
        add(
            f"gate_a_reconstruction[{index}].root",
            item.get("root"),
            item.get("reconstructed_root_blob"),
            source,
        )

    source_evidence = as_mapping(document.get("baseline_and_source_evidence"))
    authored_indexes = source_evidence.get(
        "authored_indexes", document.get("authored_indexes", [])
    )
    for index, item in enumerate(authored_indexes or []):
        if not isinstance(item, dict):
            continue
        for path_key, digest_key in (
            ("root", "root_blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        ):
            if digest_key in item:
                add(
                    f"authored_indexes[{index}].{path_key}",
                    item.get(path_key),
                    item.get(digest_key),
                )

    for index, item in enumerate(document.get("related_evidence", []) or []):
        if not isinstance(item, dict):
            continue
        for path_key, digest_key in (
            ("path", "blob"),
            ("en_mirror", "en_mirror_blob"),
            ("zh_cn_mirror", "zh_cn_mirror_blob"),
        ):
            if digest_key in item:
                add(
                    f"related_evidence[{index}].{path_key}",
                    item.get(path_key),
                    item.get(digest_key),
                )

    if "evidence_blob" in document:
        add("evidence_file", document.get("evidence_file"), document.get("evidence_blob"))

    if "d_source_blobs" in document:
        source = document.get("d_source_commit")
        entries = document.get("d_source_blobs")
        if isinstance(entries, list):
            for index, entry in enumerate(entries):
                if not isinstance(entry, str) or ":" not in entry:
                    add(f"d_source_blobs[{index}]", "", repr(entry), source)
                    continue
                name, digest = entry.rsplit(":", 1)
                add(f"d_source_blobs[{index}]", name.strip(), digest.strip(), source)

    prompt = as_mapping(document.get("prompt"))
    if "prompt_sha256" in prompt:
        add(
            "prompt.prompt_file",
            prompt.get("prompt_file"),
            prompt.get("prompt_sha256"),
            algorithm="sha256",
        )
    if "prompt_bytes" in prompt:
        add(
            "prompt.prompt_file",
            prompt.get("prompt_file"),
            prompt.get("prompt_bytes"),
            algorithm="bytes",
        )

    for index, item in enumerate(document.get("session_evidence", []) or []):
        if not isinstance(item, dict):
            continue
        field = f"session_evidence[{index}].executed_prompt_snapshot_file"
        path_key = "executed_prompt_snapshot_file"
        if "executed_prompt_sha256" in item:
            add(
                field, item.get(path_key), item.get("executed_prompt_sha256"),
                algorithm="sha256",
            )
        if "executed_prompt_bytes" in item:
            add(
                field, item.get(path_key), item.get("executed_prompt_bytes"),
                algorithm="bytes",
            )
    return pins


def load_manifest_pins(
    git: Git,
    commit: str,
    manifest_path: str,
) -> list[Pin]:
    resolved = git.resolve_commit(commit)
    raw = git.object_bytes(resolved, manifest_path)
    try:
        document = yaml.safe_load(raw.decode("utf-8"))
    except (UnicodeError, yaml.YAMLError) as exc:
        raise Incomplete(
            f"cannot parse manifest {manifest_path} at {resolved}: {exc}"
        ) from exc
    if not isinstance(document, dict):
        raise Incomplete(
            f"manifest {manifest_path} at {resolved} is not a YAML mapping"
        )
    return extract_manifest_pins(manifest_path, document, resolved)


def read_all_pins(git: Git, commit: str) -> tuple[list[str], list[Pin]]:
    resolved = git.resolve_commit(commit)
    manifests = discover_manifests(git, resolved)
    if not manifests:
        raise Incomplete(f"no manifests found in commit {resolved}")
    pins: list[Pin] = []
    for manifest_path in manifests:
        pins.extend(load_manifest_pins(git, resolved, manifest_path))
    return manifests, pins


def verify_blob_sha256_declarations(
    git: Git,
    commit: str,
    manifests: list[str],
) -> tuple[int, int, int, int, int, int, list[str]]:
    """Verify every non-empty blob_sha256 declaration in every manifest.

    These declarations are deliberately kept outside the append-only ledger
    identity model. They are independently checked against the candidate
    commit's file bytes and cannot silently become ledger-authorized pins.
    """
    pins = ok = mismatch = missing = incomplete = unbound = 0
    problems: list[str] = []

    for manifest_path in manifests:
        try:
            raw = git.object_bytes(commit, manifest_path)
            document = yaml.safe_load(raw.decode("utf-8"))
        except (UnicodeError, yaml.YAMLError, Incomplete, Violation) as exc:
            # The normal manifest loader already checks this input. Keep this
            # second pass fail-closed if the tree cannot be read consistently.
            incomplete += 1
            problems.append(f"INCOMPLETE manifest={manifest_path}: {exc}")
            continue

        if not isinstance(document, dict):
            incomplete += 1
            problems.append(
                f"INCOMPLETE manifest={manifest_path}: top-level YAML is not a mapping"
            )
            continue

        for pointer, field, declared, container in walk_declarations(document):
            # Empty/null placeholders are not blob identities.
            if declared is None or (
                isinstance(declared, str) and not declared.strip()
            ):
                continue

            pins += 1

            if isinstance(declared, bool) or not isinstance(declared, str):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer}: invalid digest declaration {declared!r}"
                )
                continue

            declared = declared.strip()
            _, path = bind_blob_sha256_path(container, field)

            if not path:
                unbound += 1
                problems.append(
                    f"UNBOUND_BLOB_SHA256 manifest={manifest_path} "
                    f"pointer={pointer} field={field} declared={declared}"
                )
                continue

            try:
                data = git.object_bytes(commit, path)
            except Violation:
                missing += 1
                problems.append(
                    f"PATH_MISSING blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer} path={path} declared={declared}"
                )
                continue
            except Incomplete as exc:
                incomplete += 1
                problems.append(
                    f"INCOMPLETE blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer} path={path}: {exc}"
                )
                continue

            actual = hashlib.sha256(data).hexdigest()
            if actual != declared.lower():
                mismatch += 1
                problems.append(
                    f"MISMATCH blob_sha256 manifest={manifest_path} "
                    f"pointer={pointer} path={path} declared={declared} "
                    f"actual={actual}"
                )
            else:
                ok += 1

    return pins, ok, mismatch, missing, incomplete, unbound, problems


def pin_map_for_manifest(
    git: Git,
    commit: str,
    manifest_path: str,
) -> dict[tuple[str, str, str, str], Pin]:
    pins = load_manifest_pins(git, commit, manifest_path)
    result: dict[tuple[str, str, str, str], Pin] = {}
    for pin in pins:
        if pin.value_identity in result:
            raise Incomplete(
                f"pin identity is not unique at {commit}: "
                f"{pin.manifest}::{pin.field}::{pin.path}::{pin.algorithm}"
            )
        result[pin.value_identity] = pin
    return result


def parse_ledger(raw: bytes) -> list[LedgerRecord]:
    """Parse a valid ledger table; a header-only table is a valid empty ledger."""
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{LEDGER_PATH} is not UTF-8: {exc}") from exc

    lines = content.splitlines()
    header_index = None
    for index, line in enumerate(lines):
        cells = [
            cell.strip().strip("`")
            for cell in line.strip().strip("|").split("|")
        ]
        if tuple(cells) == LEDGER_HEADER:
            header_index = index
            break
    if header_index is None:
        raise Incomplete(f"{LEDGER_PATH} has no exact six-column ledger header")
    if header_index + 1 >= len(lines) or not LEDGER_SEPARATOR.fullmatch(
        lines[header_index + 1].strip()
    ):
        raise Incomplete(f"{LEDGER_PATH} has an invalid Markdown table separator")

    records: list[LedgerRecord] = []
    for line_number, line in enumerate(
        lines[header_index + 2:], start=header_index + 3
    ):
        stripped = line.strip()
        if not stripped:
            continue
        if not stripped.startswith("|") or not stripped.endswith("|"):
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: ledger row must be a pipe table row"
            )
        cells = [
            cell.strip().strip("`")
            for cell in stripped[1:-1].split("|")
        ]
        if len(cells) != 6 or any(not cell for cell in cells):
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: expected six non-empty cells"
            )
        manifest, field, path, previous_pin, new_pin, repin_commit = cells
        if manifest.startswith("/") or ".." in Path(manifest).parts:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid manifest path {manifest!r}"
            )
        if path.startswith("/") or ".." in Path(path).parts:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid pinned path {path!r}"
            )
        if not field.strip():
            raise Incomplete(f"{LEDGER_PATH}:{line_number}: field must be non-empty")

        valid_previous = (
            previous_pin.isdigit()
            or bool(HEX40.fullmatch(previous_pin))
            or bool(HEX64.fullmatch(previous_pin))
        )
        valid_new = (
            new_pin.isdigit()
            or bool(HEX40.fullmatch(new_pin))
            or bool(HEX64.fullmatch(new_pin))
        )
        if not valid_previous:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid previous_pin {previous_pin!r}"
            )
        if not valid_new:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: invalid new_pin {new_pin!r}"
            )
        if not HEX40.fullmatch(repin_commit):
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: repin_commit must be a full lowercase SHA"
            )

        record = LedgerRecord(
            manifest, field, path, previous_pin, new_pin, repin_commit
        )
        if record.algorithm == "bytes":
            valid_kind = previous_pin.isdigit() and new_pin.isdigit()
        elif record.algorithm == "sha256":
            valid_kind = bool(HEX64.fullmatch(previous_pin)) and bool(
                HEX64.fullmatch(new_pin)
            )
        else:
            valid_kind = bool(HEX40.fullmatch(previous_pin)) and bool(
                HEX40.fullmatch(new_pin)
            )
        if not valid_kind:
            raise Incomplete(
                f"{LEDGER_PATH}:{line_number}: mixed pin kinds in ledger row"
            )
        records.append(record)
    return records


def pin_value_at(
    git: Git,
    commit: str,
    identity: tuple[str, str, str],
    algorithm: str,
) -> str:
    manifest_path, field, path = identity
    pins = load_manifest_pins(git, commit, manifest_path)
    matches = [
        pin for pin in pins
        if pin.field == field and pin.path == path and pin.algorithm == algorithm
    ]
    if len(matches) != 1:
        raise Incomplete(
            f"cannot uniquely resolve pin identity at {commit}: "
            f"{manifest_path}::{field}::{path}::{algorithm} (matches={len(matches)})"
        )
    return matches[0].declared


def read_baseline_commit(git: Git, target_commit: str) -> str:
    raw = git.object_bytes(target_commit, BASELINE_PATH)
    try:
        content = raw.decode("utf-8")
    except UnicodeError as exc:
        raise Incomplete(f"{BASELINE_PATH} is not UTF-8: {exc}") from exc
    match = BASELINE_COMMIT_RE.search(content)
    if not match:
        raise Incomplete(
            f"{BASELINE_PATH} does not declare "
            "'Measured against main <full-commit-sha>.'"
        )
    baseline = git.resolve_commit(match.group(1), "manifest pin baseline commit")
    if not git.is_ancestor(baseline, target_commit):
        raise Incomplete(
            f"manifest pin baseline {baseline} is not an ancestor "
            f"of target {target_commit}"
        )
    return baseline


def verify_unledgered_history(
    git: Git,
    baseline_commit: str,
    target_commit: str,
    records: list[LedgerRecord],
    target_mismatch_identities: set[tuple[str, str, str, str]],
) -> list[str]:
    """Check only target-mismatching identities after the committed baseline.

    Ledger rows are still checked against actual transitions. Rows at or before
    the baseline are historical context, not transitions to re-audit.
    """
    baseline = git.resolve_commit(baseline_commit, "manifest pin baseline")
    commits = git.first_parent_commits(baseline, target_commit)

    records_by_transition: dict[
        tuple[tuple[str, str, str, str], str], LedgerRecord
    ] = {}
    active_records: dict[
        tuple[tuple[str, str, str, str], str], LedgerRecord
    ] = {}
    for record in records:
        repin = git.resolve_commit(record.repin_commit, "ledger repin commit")
        if git.is_ancestor(repin, baseline):
            continue
        key = (record.value_identity, repin)
        if key in records_by_transition:
            raise Incomplete(
                f"duplicate ledger record for "
                f"{record.manifest}::{record.field}::{record.path} "
                f"({record.algorithm}) at {repin}"
            )
        records_by_transition[key] = record
        active_records[key] = record

    violations: list[str] = []
    scanned_transitions: set[
        tuple[tuple[str, str, str, str], str]
    ] = set()

    for commit in commits:
        parent = git.first_parent(commit)
        if parent is None:
            raise Incomplete(f"cannot inspect first parent of history commit {commit}")
        for manifest_path in git.changed_manifest_paths(parent, commit):
            if not git.has_path(parent, manifest_path):
                continue
            if not git.has_path(commit, manifest_path):
                continue
            before = pin_map_for_manifest(git, parent, manifest_path)
            after = pin_map_for_manifest(git, commit, manifest_path)

            for value_identity in sorted(set(before).intersection(after)):
                old_pin = before[value_identity]
                new_pin = after[value_identity]
                if old_pin.declared == new_pin.declared:
                    continue

                transition_key = (value_identity, commit)
                record = records_by_transition.get(transition_key)

                # Changes to unrelated identities are outside this baseline
                # authorization check unless a ledger row explicitly claims them.
                if value_identity not in target_mismatch_identities and record is None:
                    continue

                label = (
                    f"{old_pin.manifest}::{old_pin.field}::{old_pin.path}"
                    f" ({old_pin.algorithm})"
                )
                if record is None:
                    violations.append(
                        f"VIOLATION unledgered pin transition at {commit}: "
                        f"{label}: {old_pin.declared} -> {new_pin.declared}"
                    )
                    continue
                if (
                    record.previous_pin != old_pin.declared
                    or record.new_pin != new_pin.declared
                ):
                    violations.append(
                        f"VIOLATION ledger row does not authorize actual "
                        f"transition at {commit}: {label}: "
                        f"actual={old_pin.declared}->{new_pin.declared} "
                        f"ledger={record.previous_pin}->{record.new_pin}"
                    )
                    continue
                scanned_transitions.add(transition_key)

    for key, record in active_records.items():
        if key not in scanned_transitions:
            violations.append(
                f"VIOLATION ledger repin is not a matching first-parent "
                f"manifest transition: {record.manifest}::{record.field}::"
                f"{record.path} ({record.algorithm}) at {record.repin_commit}"
            )
    return violations


def verify_ledger(
    git: Git,
    target_commit: str,
    target_manifests: list[str],
    target_pins: list[Pin],
    target_mismatch_identities: set[tuple[str, str, str, str]],
    allow_missing_ledger: bool = False,
) -> tuple[list[str], int]:
    """Validate ledger chains and prove recorded transitions in Git."""
    resolved_target = git.resolve_commit(target_commit)
    tree_paths = set(
        git.run(
            "ls-tree", "-r", "--name-only", resolved_target
        ).decode("utf-8", "strict").splitlines()
    )
    if BASELINE_PATH not in tree_paths:
        return [], 0
    if LEDGER_PATH not in tree_paths:
        if allow_missing_ledger:
            return [], 0
        raise Incomplete(
            f"{LEDGER_PATH} is absent from commit {resolved_target}; "
            "ledger must be present before pin verification can pass"
        )

    records = parse_ledger(git.object_bytes(resolved_target, LEDGER_PATH))
    grouped: dict[tuple[str, str, str, str], list[LedgerRecord]] = defaultdict(list)
    for record in records:
        grouped[record.value_identity].append(record)

    target_pin_map: dict[
        tuple[str, str, str, str], list[Pin]
    ] = defaultdict(list)
    for pin in target_pins:
        target_pin_map[pin.value_identity].append(pin)

    baseline_commit = read_baseline_commit(git, resolved_target)

    for value_identity, chain in grouped.items():
        manifest_path, field, path, algorithm = value_identity
        if manifest_path not in target_manifests:
            raise Incomplete(
                f"ledger identity references absent manifest: {manifest_path}"
            )
        previous_new: str | None = None
        for record in chain:
            repin = git.resolve_commit(
                record.repin_commit,
                f"ledger repin_commit for {manifest_path}::{field}",
            )
            parent = git.first_parent(repin)
            if parent is None:
                raise Incomplete(f"repin commit {repin} has no first parent")
            if previous_new is not None and record.previous_pin != previous_new:
                raise Incomplete(
                    f"ledger history discontinuity for "
                    f"{manifest_path}::{field}::{path}: "
                    f"expected previous_pin={previous_new}, "
                    f"found {record.previous_pin}"
                )
            parent_value = pin_value_at(git, parent, record.identity, algorithm)
            repin_value = pin_value_at(git, repin, record.identity, algorithm)
            if parent_value != record.previous_pin:
                raise Incomplete(
                    f"ledger previous_pin does not match first parent for "
                    f"{manifest_path}::{field}::{path} at {repin}: "
                    f"ledger={record.previous_pin} actual={parent_value}"
                )
            if repin_value != record.new_pin:
                raise Incomplete(
                    f"ledger new_pin does not match repin commit for "
                    f"{manifest_path}::{field}::{path} at {repin}: "
                    f"ledger={record.new_pin} actual={repin_value}"
                )
            if not git.is_ancestor(repin, resolved_target):
                raise Incomplete(
                    f"ledger repin commit {repin} is not an ancestor "
                    f"of target {resolved_target}"
                )
            previous_new = record.new_pin

        latest = chain[-1].new_pin
        target_matches = target_pin_map.get(value_identity, [])
        if len(target_matches) != 1:
            raise Incomplete(
                f"latest ledger identity is not unique in target tree: "
                f"{manifest_path}::{field}::{path}::{algorithm}"
            )
        if target_matches[0].declared != latest:
            raise Incomplete(
                f"target pin does not equal latest ledger new_pin for "
                f"{manifest_path}::{field}::{path}: "
                f"ledger={latest} target={target_matches[0].declared}"
            )

    history_violations = verify_unledgered_history(
        git,
        baseline_commit,
        resolved_target,
        records,
        target_mismatch_identities,
    )
    return history_violations, len(records)


def verify(
    root: Path,
    commit: str,
    verbose: bool = True,
    allow_missing_ledger: bool = False,
) -> int:
    git = Git(root)
    resolved = git.resolve_commit(commit, "candidate commit")
    manifests, pins_list = read_all_pins(git, resolved)

    ok = mismatch = missing = incomplete = 0
    unbound = 0
    problems: list[str] = []
    mismatch_identities: set[tuple[str, str, str, str]] = set()
    pins = len(pins_list)

    for pin in pins_list:
        declared = pin.declared
        path = pin.path
        kind = pin.field

        if pin.algorithm == "bytes":
            if not declared or not re.fullmatch(r"[0-9]+", declared):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE {kind}: invalid byte-count declaration {declared!r}"
                )
                continue
        elif pin.algorithm == "sha256":
            if not HEX64.fullmatch(declared):
                incomplete += 1
                problems.append(
                    f"INCOMPLETE {kind}: invalid SHA-256 declaration {declared!r}"
                )
                continue
        elif not HEX40.fullmatch(declared):
            incomplete += 1
            problems.append(
                f"INCOMPLETE {kind}: invalid Git blob declaration {declared!r}"
            )
            continue

        if not path:
            missing += 1
            problems.append(
                f"PATH_MISSING {kind} path=<not-declared> declared={declared}"
            )
            continue

        try:
            data = git.object_bytes(pin.source_commit, path)
        except Violation as exc:
            missing += 1
            problems.append(f"{exc}; declared={declared}")
            continue
        except Incomplete as exc:
            incomplete += 1
            problems.append(f"INCOMPLETE {kind} path={path}: {exc}")
            continue

        if pin.algorithm == "sha256":
            actual = hashlib.sha256(data).hexdigest()
        elif pin.algorithm == "bytes":
            actual = str(len(data))
        else:
            actual = git_blob_sha(data)

        if actual != declared.lower():
            mismatch += 1
            mismatch_identities.add(pin.value_identity)
            problems.append(
                f"MISMATCH {kind} path={path} "
                f"declared={declared} actual={actual}"
            )
        else:
            ok += 1

    (
        blob_pins,
        blob_ok,
        blob_mismatch,
        blob_missing,
        blob_incomplete,
        blob_unbound,
        blob_problems,
    ) = verify_blob_sha256_declarations(git, resolved, manifests)

    pins += blob_pins
    ok += blob_ok
    mismatch += blob_mismatch
    missing += blob_missing
    incomplete += blob_incomplete
    unbound += blob_unbound
    problems.extend(blob_problems)

    ledger_records: int | None = None
    try:
        ledger_violations, ledger_records = verify_ledger(
            git,
            resolved,
            manifests,
            pins_list,
            mismatch_identities,
            allow_missing_ledger=allow_missing_ledger,
        )
        problems.extend(ledger_violations)
    except Violation as exc:
        problems.append(f"VIOLATION ledger={LEDGER_PATH}: {exc}")
    except Incomplete as exc:
        incomplete += 1
        problems.append(f"INCOMPLETE ledger={LEDGER_PATH}: {exc}")

    if verbose:
        print(
            f"main={resolved} manifests={len(manifests)} pins={pins} "
            f"ok={ok} mismatch={mismatch} path_missing={missing} "
            f"incomplete={incomplete} unbound={unbound}"
        )
        if ledger_records is not None:
            print(f"ledger_records={ledger_records}")
        for problem in problems:
            print(problem)

    has_violation = (
        mismatch > 0
        or missing > 0
        or unbound > 0
        or any(problem.startswith("VIOLATION ") for problem in problems)
    )
    if incomplete:
        return 2
    if has_violation:
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parents[2],
    )
    parser.add_argument("--commit", default="HEAD")
    parser.add_argument(
        "--allow-missing-ledger",
        action="store_true",
        help="Allow a pre-ledger base measurement to omit the ledger; "
             "never use for candidate verification.",
    )
    args = parser.parse_args(argv)

    try:
        git = Git(args.root)
        commit = git.resolve_commit(args.commit, "candidate commit")
        return verify(
            args.root,
            commit,
            allow_missing_ledger=args.allow_missing_ledger,
        )
    except Incomplete as exc:
        print(f"INCOMPLETE: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
``

## workflow 鍏ㄦ枃

``yaml
name: Repository hygiene

concurrency:
  group: ${{ github.workflow }}-${{ github.event.pull_request.head.sha || github.sha }}
  cancel-in-progress: true

on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
  # `Repository hygiene (hard gate)` is required; the queue only reports checks
  # produced by `merge_group`.
  merge_group:
    types: [checks_requested]
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  repository-hygiene:
    name: Repository hygiene (hard gate)
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Self-check the gate
        run: python3 scripts/test_check_repository_hygiene.py

      # One invocation, not two. This job used to run the script here with no
      # --base/--head and again below with them. The first run silently skipped
      # new-file admission and printed the same line a full run prints, so the
      # step name claimed a check it had not performed; deleting the second
      # step would have left the gate green with admission gone (#1212). The
      # script now refuses an unqualified run (exit 2, SKIPPED), and the range
      # is supplied here, where the head-tree checks and new-file admission
      # then run together in this one step.
      - name: Check committed repository hygiene and new-file admission
        env:
          # merge_group: the range is the queue candidate against the queue
          # base; pull_request: the PR head against its base; push: event.before.
          BASE_SHA: ${{ github.event_name == 'merge_group' && github.event.merge_group.base_sha || github.event_name == 'pull_request' && github.event.pull_request.base.sha || github.event.before }}
          HEAD_SHA: ${{ github.event_name == 'merge_group' && github.event.merge_group.head_sha || github.event_name == 'pull_request' && github.event.pull_request.head.sha || github.sha }}
        run: |
          python3 scripts/ci/check_repository_hygiene.py \
            --base "$BASE_SHA" \
            --head "$HEAD_SHA"

      # Every committed manifest, not the one AID-2026-001 names. The other
      # strict-parse job hard-codes a single path in both its `paths:` filter
      # and its body, so the rest were parsed by nothing. This step carries no
      # `paths:` filter of its own: the job around it runs on every pull
      # request, which is the point (AID-2026-078 AC4). The gate's self-check
      # runs first, for the same reason the other gates in this file do.
      - name: Check every work-item manifest parses
        shell: bash
        run: |
          set -euo pipefail
          python3 -c "import yaml" || python3 -m pip install --quiet --disable-pip-version-check PyYAML==6.0.2
          (cd scripts/ci && python3 -m unittest test_check_manifest_parse)
          python3 scripts/ci/check_manifest_parse.py

      - name: Measure manifest blob-pin baseline and negative sample
        env:
          GITHUB_EVENT_BEFORE: ${{ github.event.before || '' }}
          GITHUB_EVENT_MERGE_GROUP_BASE_SHA: ${{ github.event.merge_group.base_sha || '' }}
        shell: bash
        run: |
          set -euo pipefail
          BASE_SHA="$(python3 scripts/ci/resolve_manifest_blob_pin_base.py)"
          echo "Resolved merge-candidate base: $BASE_SHA"

          set +e

          # Historical base may predate the ledger. This exception is
          # deliberately scoped to this base-only measurement.
          python3 scripts/ci/check_manifest_blob_pins.py \
            --commit "$BASE_SHA" \
            --allow-missing-ledger
          base_status=$?

          # The immutable negative sample remains under the strict default.
          python3 scripts/ci/assert_manifest_blob_pin_negative.py \
            --commit 9a2063ae1fa5d905b3817cd4eddba065a06daa73
          negative_status=$?

          # Candidate verification must remain strict: missing ledger is INCOMPLETE.
          python3 scripts/ci/check_manifest_blob_pins.py \
            --commit "$GITHUB_SHA"
          candidate_status=$?
          set -e

          if [ "$base_status" -gt 1 ] || \
             [ "$negative_status" -gt 1 ] || \
             [ "$candidate_status" -gt 1 ]; then
            echo "INCOMPLETE: at least one requested scan could not be completed"
            exit 2
          fi

          if [ "$negative_status" -ne 0 ]; then
            echo "VIOLATION: immutable negative sample was not rejected with expected evidence"
            exit 1
          fi

      - name: Ratchet manifest blob pins
        env:
          BASELINE_REF: ${{ github.event.pull_request.base.sha || github.event.merge_group.base_sha || github.event.before }}
        shell: bash
        run: |
          set -euo pipefail
          test -n "$BASELINE_REF" || {
            echo "INCOMPLETE: event has no authoritative base commit"
            exit 2
          }
          git fetch --no-tags origin "$BASELINE_REF"
          python3 scripts/ci/gate_ratchet.py \
            --baseline-id manifest-blob-pins \
            --baseline scripts/ci/baselines/manifest-blob-pins.txt \
            --baseline-ref "$BASELINE_REF" \
            --format schema \
            --command "python3 scripts/ci/check_manifest_blob_pins.py --commit HEAD | sed -n '/^MISMATCH /p; /^PATH_MISSING /p; /^INCOMPLETE /p; /^UNBOUND_BLOB_SHA256 /p'"

      - name: Self-check manifest blob pin verification
        run: |
          python3 scripts/ci/test_check_manifest_blob_pins.py
          python3 tests/test_manifest_pin_ledger.py

      - name: Self-check manifest blob-pin base resolution and negative assertion
        run: |
          set -euo pipefail
          python3 -m unittest \
            scripts/ci/test_resolve_manifest_blob_pin_base.py \
            scripts/ci/test_assert_manifest_blob_pin_negative.py

      - name: Self-check the line-ending gate
        run: python3 scripts/test_check_line_endings.py

      # Reads the committed HEAD tree, not the working tree, so a CRLF blob
      # cannot be laundered by a checkout. Exemptions live only in
      # .gitattributes as `-text`; the gate asks Git rather than keeping a list.
      - name: Check committed line endings
        run: python3 scripts/ci/check_line_endings.py

      # The hand-written list below is an instance of test coverage; this pair
      # is the rule, so a new test_*.py cannot land without a workflow running
      # it. The gate's own self-check runs first: a gate nobody executes is the
      # defect it exists to catch.
      - name: Self-check the test-reachability gate
        run: python3 scripts/ci/test_check_test_reachability.py

      - name: Check that every test file is reachable from a workflow
        run: python3 scripts/ci/check_test_reachability.py

      - name: Self-check source revision pointer verification
        run: python3 scripts/test_check_source_revision_pointers.py

      # The ratchet retired on the day it went green: AID-2026-342 replaced the
      # last two NON_BLOB_REFERENCE entries, so this is now a hard gate and its
      # baseline file is deleted. A baseline with nothing left in it is the
      # exemption the ratchet rules forbid.
      - name: Verify source revision pointers
        run: python3 scripts/check_source_revision_pointers.py

      # Each listed file is unreachable by unittest discover; discovery here would silently run
      # nothing. The explicit list is the defect tracked by #834.
      - name: Run unreachable self-checks from the repository root
        shell: bash
        run: |
          set -euo pipefail
          for f in \
            08-bmcp-protocol/tests/test_protocol_index_consistency.py \
            13-engineering-decisions/technology-research/TECH-REALITY-001-A/owner-remediation/reference-model/test_i_authorization_security.py \
            reviews/architecture-breakthrough/memory-ir-compiler/prototype/test_shadow_corpus.py \
            reviews/req06-evaluation-pilot/test_evaluate.py \
            scripts/governance/bilingual/test_bilingual_scripts.py \
            scripts/governance/evidence/test_evidence_tiering.py \
            scripts/governance/evidence/test_template_example_executable.py \
            scripts/test_check_source_revision_pointers.py \
            scripts/test_precheck_delivery.py \
            tests/test_check_bilingual_docs_full.py \
            tests/test_policy_inheritance.py; do
            echo "Running $f"
            python3 -m unittest "$f"
          done

      - name: Run unreachable self-checks that require their own directory
        shell: bash
        run: |
          set -euo pipefail
          (
            cd experiments/req08-local-agent-exchange-proof
            python3 -m unittest test_exchange_demo
          )
          (
            cd experiments/req08-portable-exchange-fixture
            python3 -m unittest test_portable_exchange
          )

      # Run from this directory because test_status_migration imports sibling modules by bare name.
      # Probe for PyYAML first because the bare CI interpreter does not otherwise guarantee that dependency.
      - name: Self-check the status-migration gate
        shell: bash
        run: |
          set -euo pipefail
          python3 -c "import yaml" || python3 -m pip install --quiet --disable-pip-version-check pyyaml
          cd scripts/governance/status_migration
          python3 -m unittest test_status_migration

      # Run from this directory because test_check_traceability imports its checker by bare name.
      - name: Self-check the traceability gate
        shell: bash
        run: |
          set -euo pipefail
          cd scripts
          python3 -m unittest test_check_traceability

      # The four T-04 assertions (one row per AID, work_item_id equals its
      # directory, every row resolves to a manifest, every manifest is
      # indexed) read only the tree. They were unreachable because
      # `run_check` called `parse_registry` first inside the same try, so the
      # missing `00-governance/requirements-registry.yaml` took the whole run
      # with it (#1071). This step runs that half alone.
      #
      # It is not `|| true` and it is not a new workflow: it is a step in the
      # job that is already a required context. `merge=union` on
      # `14-ai-development/work-items/INDEX.md` is only safe because this
      # runs 閳?union turns a visible conflict into a silent duplicate row,
      # and this is what refuses the duplicate (#1064, #1069).
      - name: Check INDEX rows against the work-item tree
        run: python3 scripts/check_traceability.py --index-only

      # PR-GOVERNANCE-001 鎼? declares the required check contexts on `main`.
      # Two artifacts can contradict that declaration: this tree (a renamed job
      # leaves the document claiming a context nothing produces) and the branch
      # protection payload (a context added to protection without a document
      # change, or removed from protection while the document still lists it).
      # This holds the declaration to both. The payload is read through
      # `GET /branches/main`, which needs Contents (read) -- the permission this
      # job already has. The `/protection` endpoint needs Administration (read),
      # which the token vocabulary cannot express, and is not used.
      # Exit 2 (INCOMPLETE) is a failure here too: an unreadable condition, or an
      # unreadable platform, must never read as green.
      - name: Check declared check contexts are produced and protected
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: python3 scripts/check_declared_check_contexts.py

      # Run from this directory because test_check_declared_check_contexts
      # imports its checker by bare name.
      - name: Self-check the declared-check-contexts gate
        shell: bash
        run: |
          set -euo pipefail
          cd scripts
          python3 -m unittest -v test_check_declared_check_contexts

      # A declared context produced by a workflow that never subscribes to
      # `merge_group` is absent from every queue candidate, and the declared-
      # contexts gate cannot see it: it compares names, not event wiring.
      # #1453 dropped the `merge_group` block from document-management.yml and
      # `GOV-DOC-002 metadata checks` left the queue silently. This holds the
      # declaration to the wiring, and document-management.yml to target-branch
      # serialization (`queue: max`, `merge_group.base_ref`).
      - name: Check platform-required contexts are wired to merge_group
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: python3 scripts/check_required_contexts_merge_group.py

      - name: Self-check the merge_group wiring gate
        shell: bash
        run: |
          set -euo pipefail
          cd scripts
          python3 -m unittest -v test_check_required_contexts_merge_group

      - name: Probe declared-check-contexts exit contracts
        run: python3 scripts/probe_declared_check_contexts.py

      - name: Mutation-test declared-check-contexts invariants
        run: python3 scripts/run_declared_check_contexts_mutation_tests.py

      # PR #1014 split session-evidence.yml into three jobs to fix a defect that
      # survived 18 consecutive failing runs. Nothing stops it being collapsed
      # back, and the collapse is silent: the gate keeps reporting PASS while it
      # has stopped being independent. This holds the workflow to that shape.
      # It lives here, not in tests/session_evidence/, because that directory is
      # checked out from the base revision by design and so could never see a
      # change to the workflow under test. Exit 2 (INCOMPLETE) is a failure here
      # too: an unreadable condition must never read as green.
      - name: Check the session-evidence workflow keeps its three-job shape
        run: python3 scripts/check_session_evidence_workflow_shape.py

      # Run from this directory because the self-check imports its checker by
      # bare name.
      - name: Self-check the session-evidence workflow shape gate
        shell: bash
        run: |
          set -euo pipefail
          cd scripts
          python3 -m unittest test_check_session_evidence_workflow_shape
``

<!-- round 5 : N25e-fix-AID-2026-033.md -->

# 钀界洏鍚庢祴璇曠粨鏋滐細14 涓噷 13 杩囷紝1 涓け璐ャ€傝缁欎慨姝?EDIT銆?
宸叉寜浣犱笂涓€杞殑 30 涓?FIND/REPLACE 鍏ㄩ儴鏈烘钀界洏锛堟瘡涓?FIND 鍦ㄧ洰鏍囨枃浠堕噷**鎭板ソ鍑虹幇 1 娆?*锛屽叏閮ㄦ浛鎹㈡垚鍔燂級銆俙failure_set_diff.py` 涓?`test_failure_set_diff.py` 鎸夋暣鏂囦欢鍐欏叆銆?
楠岃瘉缁撴灉锛?
```
failure_set_diff.py --self-check            -> PASS
python -m unittest test_failure_set_diff    -> Ran 10 tests / OK
python -m unittest test_check_manifest_blob_pins -> Ran 14 tests / FAILED (errors=1)
```

澶辫触鍘熸枃锛堥€愬瓧锛夛細

```
Traceback (most recent call last):
  File "D:\code\wt-033\scripts\ci\test_check_manifest_blob_pins.py", line 147, in test_diff_failure_set_error_returns_two
    status = checker.diff_failure_sets(Path("."), "base", "candidate")
             ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "D:\code\wt-033\scripts\ci\check_manifest_blob_pins.py", line 1212, in diff_failure_sets
    base_failures = scan_failure_set(root, base)
  File "...\unittest\mock.py", line 1193, in _execute_mock_call
    raise effect
failure_set_diff.FailureSetError: duplicate key
```

## 鐜拌瀹炵幇锛堣惤鐩樺悗锛岀 1207鈥?218 琛岋級

```python
def diff_failure_sets(root: Path, base_ref: str, candidate_ref: str) -> int:
    git = Git(root)
    base = git.resolve_commit(base_ref, "diff base commit")
    candidate = git.resolve_commit(candidate_ref, "candidate commit")

    base_failures = scan_failure_set(root, base)
    candidate_failures = scan_failure_set(root, candidate)

    new_failures = compare_failure_sets(base_failures, candidate_failures)
    for failure in new_failures:
        print(f"NEW: {failure!r}")
    return 1 if new_failures else 0
```

## 璇风粰涓や欢浜?
1. `===EDIT=== scripts/ci/check_manifest_blob_pins.py`锛孎IND 鐢ㄤ笂闈㈤偅娈甸€愬瓧鍘熸枃锛孯EPLACE 涓轰慨姝ｇ増锛歚FailureSetError` 蹇呴』琚崟鑾峰苟杩斿洖 2锛坰tderr 鎵?`INCOMPLETE: <鍘熷洜>`锛夛紝涓嶅緱璁╁紓甯哥┛閫忋€俙Incomplete` 涓?`Git` 瑙ｆ瀽澶辫触涔熷簲杩斿洖 2銆?2. 涓€鍙ヨ瘽鍥炵瓟锛歚NEW:` 琛岀幇鍦ㄧ敤 `{failure!r}`锛坉ataclass repr锛夛紝鑰屽叡浜師璇?`compare()` 鐢?`json.dumps`銆?*鍝釜鏄鑼冭緭鍑?*锛熷鏋滆鑼冩槸 JSON锛岃鍦ㄥ悓涓€ EDIT 閲屼竴骞舵敼鎺夛紙骞惰鏄?`test_check_manifest_blob_pins.py` 閲屾槸鍚︽湁娴嬭瘯渚濊禆 `NEW: ` 鍓嶇紑鈥斺€旀湁灏变繚鎸佸墠缂€銆佸彧鏀瑰墠缂€涔嬪悗鐨勮浇鑽凤級銆?
鍙粰 EDIT锛屼笉瑕侀噸鍙戞暣鏂囦欢锛屼笉瑕侀噸澶嶈В閲娿€?

<!-- round 6 : N25f-fix3-AID-2026-033.md -->

# 涓変釜钀界洏闃诲锛屼竴璧风粰锛屽埆鎷嗚疆娆?
## 闃诲 1锛歚failure.to_dict()` 涓嶅瓨鍦?
浣犵粰鐨?REPLACE 閲岋細

```python
print(f"NEW: {json.dumps(failure.to_dict(), ensure_ascii=False, sort_keys=True)}")
```

浣?`scripts/ci/failure_set_diff.py`锛堝氨鏄綘鑷繁浜у嚭鐨勯偅浠斤紝宸茶惤鐩樺苟閫氳繃 10 涓祴璇曪級閲?`Failure` 鍙湁锛?
```python
@dataclass(frozen=True)
class Failure:
    key: FailureKey
    evidence: dict[str, Any]
```

**娌℃湁 `to_dict()`**锛屽彧鏈?`FailureKey.as_dict()`銆傜収杩欐牱钀界洏锛屼竴鏃︾湡鐨勫瓨鍦ㄦ柊澧炶繚渚嬪氨浼?`AttributeError`銆?
璇蜂簩閫変竴骞剁粰鍑哄搴?EDIT锛?
- (A) 鍦?`failure_set_diff.py` 缁?`Failure` 鍔?`to_dict()`锛堣繑鍥?`{"key": ..., "evidence": ...}`锛夛紝妫€鏌ュ櫒璋冪敤瀹冿紱鎴?- (B) 妫€鏌ュ櫒鍐呰仈鏋勯€?`{"key": failure.key.as_dict(), "evidence": failure.evidence}`銆?
鎴戝€惧悜 (A)锛歚compare()` 閲屽凡缁忓湪鎵嬪啓鍚屾牱鐨勭粨鏋勶紝鍔?`to_dict()` 鍚庝袱澶勯兘鑳藉鐢ㄥ畠锛堝皯涓€澶勯噸澶嶏級銆傝嫢浣犻€?(A)锛岃**鍚屾椂**缁欏嚭 `failure_set_diff.py` 鐨?EDIT锛屾妸 `compare()` 閲岄偅娈垫墜鍐?dict 鎹㈡垚 `failure.to_dict()`銆?
## 闃诲 2锛氱紪鍙蜂笉涓€鑷?
浣犱笂涓€杞紙N25d锛夌粰鐨?INDEX EDIT 鎻掑叆鐨勬槸 **`AID-2026-381`**锛?
```
| [AID-2026-381](AID-2026-381/manifest.yaml) | Add base-relative structured failure-set comparison to manifest blob-pin verification | ... |
```

浣嗗叏閮ㄥ伐浣滈」鏂囦欢锛坢anifest / evidence / session-evidence / prompt-v1锛夐兘鏄?**`AID-2026-033`**銆傛垜瀹炴祴 `git grep -o -E 'AID-2026-033' origin/main` 闆跺懡涓€乣git branch -r --list '*033*'` 涔熸棤 AID 鍒嗘敮鍗犵敤銆?
璇疯鍐冲苟缁欐渶缁?INDEX 琛岋細**缁熶竴鐢?`AID-2026-033`**锛堣嫢浣犲潥鎸?381锛岃璇存槑涓轰粈涔堬紝骞舵妸鍥涗釜宸ヤ綔椤规枃浠堕噷鐨勭紪鍙蜂竴骞舵敼鎺夛級銆?
## 闃诲 3锛欼ssue 姝ｆ枃鏃ユ湡閿欎簡

浣犵粰鐨?Issue 姝ｆ枃绗竴娈靛啓锛?
> The required `Repository hygiene (hard gate)` blocked 19 of 20 open PRs for 155 minutes **on 2026-11-27**.

瀹炴祴鏄?**2026-11-28**锛歚12:51:56` 棣栨绾紙`2ab66153` 寮曞叆 ledger锛夛紝`12:53:13` main 鍋滃湪 `f0843a8f`锛宍15:28:11` #1543 鍚堝叆锛宍15:28:19` 杞豢銆傚叏閮ㄦ槸 `2026-11-28 +0800`銆?
璇风粰**淇鍚庣殑 Issue 姝ｆ枃鍏ㄦ枃**锛堜繚鎸佸師缁撴瀯锛屽彧鏀逛簨瀹為敊璇紱鑻ヨ繕鏈夊叾瀹冩棩鏈?鏁板瓧闇€瑕佹牳瀵癸紝涓€骞舵敼锛夈€傛垜浼氱敤瀹冨缓 Issue锛岀紪鍙峰洖濉繘 manifest 鐨?`tracking_issue` 涓?session-evidence 鐨?`{{TRACKING_ISSUE}}`銆?
---

## 浜や粯鏍煎紡

- 涓変釜闃诲鍚勭粰 `===EDIT===`锛團IND 閫愬瓧銆佸敮涓€锛夋垨 `===FILE===`锛堟暣鏂囦欢锛夈€?- Issue 姝ｆ枃缁欎竴涓?`===ISSUE===` 鍧楋紝鍚爣棰樹竴琛?+ 姝ｆ枃鍏ㄦ枃銆?- 涓嶈閲嶅彂宸茬粡鑳界敤鐨勬枃浠躲€?

<!-- round 7 : N25g-find-AID-2026-033.md -->

# 涓€涓?FIND 娌″涓婏細`compare()` 閲岄偅娈垫槸璺ㄨ鍐欑殑锛屼綘鐨?FIND 鏄崟琛?
浣犵粰鐨勭浜屼釜 EDIT锛堟妸 `compare()` 閲屾墜鍐?dict 鎹㈡垚 `failure.to_dict()`锛夎惤鐩樺け璐ワ細FIND 鍦ㄦ枃浠堕噷 **0 娆″懡涓?*锛屽洜涓轰綘鍐欑殑鏄崟琛屽舰寮忥紝瀹為檯鏂囦欢閲屾槸璺ㄨ褰㈠紡銆?
鏂囦欢褰撳墠鐪熷疄鍐呭锛坄scripts/ci/failure_set_diff.py` 绗?154鈥?65 琛岋紝閫愬瓧锛夛細

```python
    for failure in new:
        print(
            "NEW: "
            + json.dumps(
                {
                    "key": failure.key.as_dict(),
                    "evidence": failure.evidence,
                },
                ensure_ascii=False,
                sort_keys=True,
            )
        )
```

鍏朵綑涓変釜 EDIT 宸叉垚鍔熻惤鐩橈紙`Failure.to_dict()`銆乣import json`銆乣diff_failure_sets()` 鐨?try/except锛夛紝姣忎釜 FIND 鎭板ソ鍛戒腑 1 娆°€?
璇峰彧缁欒繖涓€涓?`===EDIT===`锛欶IND 鐢ㄤ笂闈㈤偅娈?*閫愬瓧**锛堝惈缂╄繘锛夛紝REPLACE 鐢?`failure.to_dict()`銆備笉瑕侀噸鍙戝叾瀹冨潡銆?
椤轰究纭涓€鍙ワ紙涓€鍙ヨ瘽鍗冲彲锛夛細`Failure.to_dict()` 宸茬粡鍔犱簡锛宍compare()` 鏀规垚 `json.dumps(failure.to_dict(), ensure_ascii=False, sort_keys=True)` 涔嬪悗锛宍_self_check()` 涓?`test_failure_set_diff.py` 閲岀殑鏂█鏄惁浠嶅叏閮ㄦ垚绔嬶紙瀹冧滑鏂█鐨勬槸 `compare_failure_sets()` 鐨勮繑鍥炲€硷紝涓嶆槸鎵撳嵃鏂囨湰鈥斺€旀垜棰勬湡鎴愮珛锛屼絾瑕佷綘纭锛夈€?

<!-- round 8 : N25h-merge-tests-AID-2026-033.md -->

# 浣犱笂涓€杞殑 `===FILE===` 鎶?main 涓?17 涓棦鏈夋祴璇曞叏鍒犱簡

钀界洏鍚庡彂鐜帮細`scripts/ci/test_check_manifest_blob_pins.py` 琚暣鏂囦欢瑕嗙洊锛岀粨鏋?
```
main_tests=17
branch_tests=14
overlap=0
lost=17
```

17 涓棦鏈?pin 楠岃瘉娴嬭瘯锛坄test_bound_blob_sha256_*`銆乣test_cross_commit_pin_*`銆乣test_nested_authored_index_mirror_pin_is_checked`銆乣test_every_enumerated_path_digest_pair_is_validated` 绛夛級鍏ㄩ儴娑堝け锛屾崲鎴愪簡浣犲啓鐨?14 涓樊鍒嗘祴璇曘€?*杩欐槸瑕嗙洊搴﹀噣鎹熷け锛屼笉鑳芥帴鍙椼€?*

锛堜綘涓婁竴杞嚜宸变篃鍦ㄦ鏂囬噷鍐欒繃銆屼笂杩版祴璇曟柟娉曢渶瑕佸悎鍏ョ幇鏈?`unittest.TestCase`锛屼笉鑳芥浛鎹㈡暣涓祴璇曟枃浠躲€嶁€斺€旂劧鍚庣粰浜嗘暣鏂囦欢銆傝繖娆℃寜浣犻偅鏉¤姹傚仛銆傦級

## 瑕佹眰

缁?*鍚堝苟鍚庣殑瀹屾暣鏂囦欢**锛歚===FILE=== scripts/ci/test_check_manifest_blob_pins.py`

- 淇濈暀 main 涓婂叏閮?17 涓棦鏈夋祴璇曪紝**涓€瀛椾笉鏀?*鍏舵柇瑷€璇箟锛堝彲璋冩暣缂╄繘/绫诲綊灞烇級銆?- 杩藉姞浣犵殑 14 涓柊娴嬭瘯銆?- 澶嶇敤鏃㈡湁 fixture锛坄ROOT`銆乣self.commit`銆乣self.run_checker` 绛夛紝鎸?main 鏂囦欢閲岀殑鐪熷疄瀹氫箟锛夈€?- 濡傛灉鏂版祴璇曢渶瑕佺殑 helper 鍦?checker 閲屼笉瀛樺湪锛?*涓嶈鍙戞槑**锛氬湪姝ｆ枃閲屽垪鍑烘潵锛屾垜鍥炴姇缁欐鏌ュ櫒琛ャ€?- 鏈€缁?`python -m unittest test_check_manifest_blob_pins` 蹇呴』鍏ㄧ豢銆?
## 鎴戣繖杈瑰凡璺戦€氱殑楠岃瘉锛堜緵浣犲啓娴嬭瘯鏃跺榻愮湡瀹炶涓猴級

```
test_failure_set_diff:             Ran 10 tests  OK
test_check_manifest_blob_pins:     Ran 14 tests  OK   (浣犱笂涓€杞偅 14 涓紝鍏ㄨ繃)
failure_set_diff --self-check:     PASS

(a) --commit f0843a8f --diff-base 0194920a   -> exit 1
    NEW: NON_ANCESTOR_REPIN              x2  (AID-2026-101/102)
    NEW: NON_MATCHING_REPIN_TRANSITION   x2  (AID-2026-101/102)
(b) --commit 0194920a --diff-base 0194920a   -> exit 0
(c) --commit f0843a8f --diff-base f0843a8f   -> exit 0     鈫?姝婚攣楠屾敹鍏抽敭
(d) --commit origin/main (缁濆)              -> exit 1  (PATH_MISSING x2锛屼笌 main 涓€鑷?
(f) --diff-base + --allow-missing-ledger     -> exit 2  (鎷掔粷缁勫悎)

gate_ratchet锛坰tep 7 绛変环锛屽惈鏂板姞鐨?VIOLATION 鍓嶇紑锛?
    ratchet: base=2 candidate=2 added=0 removed=0
    ratchet: current=2 regressions=0 remaining_fixed=0
    ratchet: PASS - failure set matches the authorized baseline.

鍙樺紓锛堝湪 failure_set_diff.py 涓婏級:
    M1 set(candidate)-set(base) -> set(candidate):
        FAIL test_candidate_addition_is_red
        FAIL test_empty_difference
        FAIL test_line_number_is_not_part_of_identity
    M2 difference -> []:
        FAIL test_candidate_addition_is_red
        FAIL test_different_subjects_are_distinct
        FAIL test_different_violation_types_are_distinct
        FAIL test_new_failure_is_detected
    杩樺師鍚庡璺?OK
```

娉ㄦ剰锛氫綘涓婁竴杞娴嬬殑鍙樺紓绾㈡祴璇曞悕锛坄test_base_violation_removed_is_green`銆乣test_new_failure_is_detected` 绛夛級涓庡疄闄呬笉瀹屽叏涓€鑷达紝瀹為檯绾㈠悕浠ヤ笂闈负鍑嗐€?
## main 涓婄殑鍘熸祴璇曟枃浠讹紙閫愬瓧锛?7 涓祴璇曪級

``python
#!/usr/bin/env python3
"""Tests for committed-byte manifest blob-pin verification."""
import hashlib
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
GATE = HERE / "check_manifest_blob_pins.py"


def git(root, *args, data=None):
    return subprocess.run(["git", *args], cwd=root, input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, check=True).stdout.decode().strip()


def commit_tree(root, files):
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())
    git(root, "add", ".")
    git(root, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
        "commit", "-m", "fixture")
    return git(root, "rev-parse", "HEAD")


class BlobPinsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def run_gate(self, commit="HEAD"):
        p = subprocess.run([sys.executable, str(GATE), "--root", str(self.root),
                            "--commit", commit], text=True, capture_output=True)
        return p.returncode, p.stdout, p.stderr

    def manifest(self, path, digest):
        return ("work_item_id: AID-2026-900\n"
                f"root: {path}\nroot_blob: \"{digest}\"\n")

    @staticmethod
    def blob_sha(data):
        return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()

    def test_valid_pin_is_silent_about_individual_pin(self):
        data = b"committed bytes\n"
        sha = self.blob_sha(data)
        commit = commit_tree(self.root, {
            "README.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                self.manifest("README.md", sha),
        })
        code, out, err = self.run_gate(commit)
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0", out)
        self.assertNotIn("MISMATCH", out)

    def test_nested_authored_index_mirror_pin_is_checked(self):
        data = b"authored mirror bytes\n"
        wrong = "0" * 40
        commit_tree(self.root, {
            "docs/en/05-memory-runtime/README.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                ("baseline_and_source_evidence:\n"
                 "  authored_indexes:\n"
                 "    - en_mirror: docs/en/05-memory-runtime/README.md\n"
                 f"      en_mirror_blob: \"{wrong}\"\n"),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("MISMATCH authored_indexes[0].en_mirror", out)
        self.assertIn(f"declared={wrong}", out)
        self.assertIn(f"actual={self.blob_sha(data)}", out)

    def test_changed_byte_is_rejected_with_declared_and_actual_digest(self):
        data = b"committed bytes\n"
        wrong = "0" * 40
        commit_tree(self.root, {
            "README.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                self.manifest("README.md", wrong),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn(f"declared={wrong}", out)
        self.assertIn(f"actual={self.blob_sha(data)}", out)
        print(out.strip())

    def test_deleted_path_is_rejected_and_named(self):
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                self.manifest("missing.md", "1" * 40),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("PATH_MISSING", out)
        self.assertIn("path=missing.md", out)
        print(out.strip())

    def test_cross_commit_pin_reads_the_declared_source_commit(self):
        source_data = b"source revision\n"
        source = commit_tree(self.root, {"source.md": source_data})
        source_sha = self.blob_sha(source_data)
        candidate = commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                ("d_source_commit: " + source + "\n"
                 "d_source_blobs:\n"
                 f"  - 'source.md: {source_sha}'\n"),
        })
        code, out, err = self.run_gate(candidate)
        self.assertEqual(code, 0, out + err)

    def test_unavailable_cross_commit_is_incomplete_not_pass(self):
        commit_tree(self.root, {
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                ("d_source_commit: " + "f" * 40 + "\n"
                 "d_source_blobs:\n  - 'source.md: " + "1" * 40 + "'\n"),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 2, out + err)
        self.assertIn("INCOMPLETE", out)
        print(out.strip())

    def test_prompt_sha256_and_byte_count_are_both_checked(self):
        data = b"prompt\n"
        commit_tree(self.root, {
            "prompt.md": data,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                ("prompt:\n  prompt_file: prompt.md\n"
                 f"  prompt_sha256: {hashlib.sha256(data).hexdigest()}\n"
                 f"  prompt_bytes: {len(data)}\n"),
        })
        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=2 ok=2 mismatch=0", out)

    def test_empty_tree_is_incomplete(self):
        code, out, err = self.run_gate()
        self.assertEqual(code, 2)
        self.assertIn("INCOMPLETE", err)

    def test_neighbouring_digest_key_does_not_verify_target_pair(self):
        """Kills a resolver that reads pair A's digest from pair B's sibling key."""
        data_a = b"pair A committed bytes\n"
        data_b = b"pair B committed bytes\n"
        digest_a = self.blob_sha(data_a)
        digest_b = self.blob_sha(data_b)
        wrong = "0" * 40
        manifest = (
            "work_item_id: AID-2026-900\n"
            "baseline_and_source_evidence:\n"
            "  authored_indexes:\n"
            "    - root: pair-a.md\n"
            f"      root_blob: \"{wrong}\"\n"
            "      en_mirror: pair-b.md\n"
            f"      en_mirror_blob: \"{digest_a}\"\n"
        )
        commit_tree(self.root, {
            "pair-a.md": data_a,
            "pair-b.md": data_b,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2 ok=0 mismatch=2 path_missing=0 incomplete=0", out)
        self.assertIn(
            f"MISMATCH authored_indexes[0].root path=pair-a.md "
            f"declared={wrong} actual={digest_a}",
            out,
        )
        self.assertIn(
            f"MISMATCH authored_indexes[0].en_mirror path=pair-b.md "
            f"declared={digest_a} actual={digest_b}",
            out,
        )

    def test_path_key_identity_uses_en_mirror_path_not_neighbour_file(self):
        """Kills a resolver that prefers root when resolving en_mirror."""
        data_root = b"root file bytes\n"
        data_mirror = b"en mirror file bytes\n"
        digest_root = self.blob_sha(data_root)
        digest_mirror = self.blob_sha(data_mirror)
        manifest = (
            "work_item_id: AID-2026-900\n"
            "baseline_and_source_evidence:\n"
            "  authored_indexes:\n"
            "    - root: file-root.md\n"
            f"      root_blob: \"{digest_root}\"\n"
            "      en_mirror: file-en.md\n"
            f"      en_mirror_blob: \"{digest_root}\"\n"
        )
        commit_tree(self.root, {
            "file-root.md": data_root,
            "file-en.md": data_mirror,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2 ok=1 mismatch=1 path_missing=0 incomplete=0", out)
        self.assertIn(
            f"MISMATCH authored_indexes[0].en_mirror path=file-en.md "
            f"declared={digest_root} actual={self.blob_sha(data_mirror)}",
            out,
        )
        self.assertNotIn("MISMATCH authored_indexes[0].root", out)
        self.assertNotIn("path=file-root.md declared=", out)

    def test_cross_identity_isolation_reports_only_the_wrong_pin(self):
        """Kills a resolver that reuses one identity's digest while checking another."""
        data_a = b"correct identity A\n"
        data_b = b"wrong identity B\n"
        digest_a = self.blob_sha(data_a)
        wrong = "0" * 40
        manifest = (
            "work_item_id: AID-2026-900\n"
            "baseline_and_source_evidence:\n"
            "  authored_indexes:\n"
            "    - root: identity-a.md\n"
            f"      root_blob: \"{digest_a}\"\n"
            "    - root: identity-b.md\n"
            f"      root_blob: \"{wrong}\"\n"
        )
        commit_tree(self.root, {
            "identity-a.md": data_a,
            "identity-b.md": data_b,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest,
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2 ok=1 mismatch=1 path_missing=0 incomplete=0", out)
        self.assertIn(
            f"MISMATCH authored_indexes[1].root path=identity-b.md "
            f"declared={wrong} actual={self.blob_sha(data_b)}",
            out,
        )
        self.assertNotIn("MISMATCH authored_indexes[0].root", out)

    def test_every_enumerated_path_digest_pair_is_validated(self):
        """Kills omissions or path/digest mis-associations in the checker's enumerated families."""
        reconstructed_data = b"historical reconstructed bytes\n"
        source_data = b"historical D source bytes\n"
        source_commit = commit_tree(self.root, {
            "historical/reconstructed.md": reconstructed_data,
            "historical/source.md": source_data,
        })

        files = {
            "top-root.md": b"top root\n",
            "top-en.md": b"top english mirror\n",
            "top-zh.md": b"top chinese mirror\n",
            "auth-root.md": b"authored root\n",
            "auth-en.md": b"authored english mirror\n",
            "auth-zh.md": b"authored chinese mirror\n",
            "related-path.md": b"related evidence\n",
            "related-en.md": b"related english mirror\n",
            "related-zh.md": b"related chinese mirror\n",
            "execution-evidence.md": b"execution evidence\n",
            "prompt.md": b"prompt snapshot\n",
            "session-prompt.md": b"session prompt snapshot\n",
        }

        def sha(name):
            return self.blob_sha(files[name])

        prompt_data = files["prompt.md"]
        session_data = files["session-prompt.md"]
        document = {
            "work_item_id": "AID-2026-900",
            "root": "top-root.md",
            "root_blob": sha("top-root.md"),
            "en_mirror": "top-en.md",
            "en_mirror_blob": sha("top-en.md"),
            "zh_cn_mirror": "top-zh.md",
            "zh_cn_mirror_blob": sha("top-zh.md"),
            "baseline_and_source_evidence": {
                "authored_indexes": [
                    {
                        "root": "auth-root.md",
                        "root_blob": sha("auth-root.md"),
                        "en_mirror": "auth-en.md",
                        "en_mirror_blob": sha("auth-en.md"),
                        "zh_cn_mirror": "auth-zh.md",
                        "zh_cn_mirror_blob": sha("auth-zh.md"),
                    }
                ]
            },
            "related_evidence": [
                {
                    "path": "related-path.md",
                    "blob": sha("related-path.md"),
                    "en_mirror": "related-en.md",
                    "en_mirror_blob": sha("related-en.md"),
                    "zh_cn_mirror": "related-zh.md",
                    "zh_cn_mirror_blob": sha("related-zh.md"),
                }
            ],
            "gate_a_reconstruction": [
                {
                    "root": "historical/reconstructed.md",
                    "reconstructed_root_blob": self.blob_sha(reconstructed_data),
                    "source_commit": source_commit,
                }
            ],
            "evidence_file": "execution-evidence.md",
            "evidence_blob": sha("execution-evidence.md"),
            "d_source_commit": source_commit,
            "d_source_blobs": [
                "historical/source.md: " + self.blob_sha(source_data)
            ],
            "prompt": {
                "prompt_file": "prompt.md",
                "prompt_sha256": hashlib.sha256(prompt_data).hexdigest(),
                "prompt_bytes": len(prompt_data),
            },
            "session_evidence": [
                {
                    "executed_prompt_snapshot_file": "session-prompt.md",
                    "executed_prompt_sha256": hashlib.sha256(session_data).hexdigest(),
                    "executed_prompt_bytes": len(session_data),
                }
            ],
        }
        candidate_files = dict(files)
        candidate_files[
            "14-ai-development/work-items/AID-2026-900/manifest.yaml"
        ] = yaml.safe_dump(document, sort_keys=False)
        commit_tree(self.root, candidate_files)

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn(
            "pins=16 ok=16 mismatch=0 path_missing=0 incomplete=0",
            out,
        )
        self.assertNotIn("MISMATCH", out)
        self.assertNotIn("INCOMPLETE", out)

    def test_related_evidence_mirror_pair_substitution_is_named(self):
        """Kills a resolver that swaps both related-evidence mirror identities."""
        data_en = b"related English mirror bytes\n"
        data_zh = b"related Chinese mirror bytes\n"
        digest_en = self.blob_sha(data_en)
        digest_zh = self.blob_sha(data_zh)
        document = {
            "work_item_id": "AID-2026-900",
            "related_evidence": [
                {
                    "en_mirror": "related-en.md",
                    "en_mirror_blob": digest_zh,
                    "zh_cn_mirror": "related-zh.md",
                    "zh_cn_mirror_blob": digest_zh,
                }
            ],
        }
        commit_tree(self.root, {
            "related-en.md": data_en,
            "related-zh.md": data_zh,
            "14-ai-development/work-items/AID-2026-900/manifest.yaml":
                yaml.safe_dump(document, sort_keys=False),
        })

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn("pins=2 ok=1 mismatch=1 path_missing=0 incomplete=0", out)
        self.assertIn(
            f"MISMATCH related_evidence[0].en_mirror path=related-en.md "
            f"declared={digest_zh} actual={digest_en}",
            out,
        )
        self.assertNotIn("MISMATCH related_evidence[0].zh_cn_mirror", out)
        self.assertNotIn("MISMATCH related_evidence[0].en_mirror path=related-zh.md", out)


class UnboundBlobSha256Test(unittest.TestCase):
    """PR #1417 comment 7212343821: an unbound blob_sha256 is a violation."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        git(self.root, "init", "-q")

    def tearDown(self):
        self.tmp.cleanup()

    def run_gate(self):
        p = subprocess.run([sys.executable, str(GATE), "--root", str(self.root),
                            "--commit", "HEAD"], text=True, capture_output=True)
        return p.returncode, p.stdout, p.stderr

    def commit_manifest(self, manifest, extra=None):
        files = {"14-ai-development/work-items/AID-2026-900/manifest.yaml": manifest}
        files.update(extra or {})
        return commit_tree(self.root, files)

    def test_bound_blob_sha256_with_matching_digest_passes(self):
        data = b"bound artifact bytes\n"
        manifest = ("work_item_id: AID-2026-900\n"
                    "artifact_pins:\n"
                    "  model_path: model.md\n"
                    f"  model_blob_sha256: \"{hashlib.sha256(data).hexdigest()}\"\n")
        self.commit_manifest(manifest, {"model.md": data})

        code, out, err = self.run_gate()
        self.assertEqual(code, 0, out + err)
        self.assertIn("pins=1 ok=1 mismatch=0 path_missing=0 incomplete=0 unbound=0", out)
        self.assertNotIn("UNBOUND_BLOB_SHA256", out)

    def test_bound_blob_sha256_with_wrong_digest_is_mismatch(self):
        data = b"bound artifact bytes\n"
        wrong = "0" * 64
        manifest = ("work_item_id: AID-2026-900\n"
                    "artifact_pins:\n"
                    "  model_path: model.md\n"
                    f"  model_blob_sha256: \"{wrong}\"\n")
        self.commit_manifest(manifest, {"model.md": data})

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn(
            f"MISMATCH blob_sha256 manifest=14-ai-development/work-items/AID-2026-900/"
            f"manifest.yaml pointer=/artifact_pins/model_blob_sha256 path=model.md "
            f"declared={wrong} actual={hashlib.sha256(data).hexdigest()}",
            out,
        )
        self.assertNotIn("UNBOUND_BLOB_SHA256", out)

    def test_bound_blob_sha256_with_missing_target_is_path_missing(self):
        digest = "1" * 64
        manifest = ("work_item_id: AID-2026-900\n"
                    "artifact_pins:\n"
                    "  model_path: absent.md\n"
                    f"  model_blob_sha256: \"{digest}\"\n")
        self.commit_manifest(manifest)

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn(
            "PATH_MISSING blob_sha256 manifest=14-ai-development/work-items/AID-2026-900/"
            f"manifest.yaml pointer=/artifact_pins/model_blob_sha256 path=absent.md "
            f"declared={digest}",
            out,
        )
        self.assertNotIn("UNBOUND_BLOB_SHA256", out)

    def test_digest_without_path_is_unbound_and_fails(self):
        digest = "8324ec551749c2d50067967e4a445b26a6683008a4fa52e02da02a9976417a15"
        manifest = ("work_item_id: AID-2026-900\n"
                    "measurement_basis:\n"
                    f"  model_blob_sha256_lf: \"{digest}\"\n")
        self.commit_manifest(manifest)

        code, out, err = self.run_gate()
        self.assertEqual(code, 1, out + err)
        self.assertIn(
            "UNBOUND_BLOB_SHA256 manifest=14-ai-development/work-items/AID-2026-900/"
            "manifest.yaml pointer=/measurement_basis/model_blob_sha256_lf "
            f"field=model_blob_sha256_lf declared={digest}",
            out,
        )
        self.assertIn("unbound=1", out)
        self.assertNotIn("PATH_MISSING", out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
``

## 浣犱笂涓€杞啓鐨?14 涓祴璇曪紙褰撳墠鍦ㄥ垎鏀笂锛屽叏缁匡級

``python
#!/usr/bin/env python3
"""Tests for manifest blob-pin verification and base-relative failure sets."""
from __future__ import annotations

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import check_manifest_blob_pins as checker
from failure_set_diff import Failure, FailureSetError, make_failure_key


class FailureFindingTests(unittest.TestCase):
    def test_finding_key_is_stable_and_excludes_evidence(self):
        first = checker.Finding(
            "MISMATCH",
            "14-ai-development/work-items/AID-2026-001/manifest.yaml",
            "index.root",
            "README.md",
            "git",
            "declared=aaa actual=bbb",
        )
        second = checker.Finding(
            "MISMATCH",
            "14-ai-development/work-items/AID-2026-001/manifest.yaml",
            "index.root",
            "README.md",
            "git",
            "declared=aaa actual=ccc",
        )
        self.assertEqual(first.as_failure().key, second.as_failure().key)

    def test_distinct_violation_types_have_distinct_keys(self):
        mismatch = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "index.root", "README.md",
            "git", "mismatch",
        )
        missing = checker.Finding(
            "PATH_MISSING", "A/manifest.yaml", "index.root", "README.md",
            "git", "missing",
        )
        self.assertNotEqual(
            mismatch.as_failure().key,
            missing.as_failure().key,
        )

    def test_distinct_paths_have_distinct_keys(self):
        first = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "index.root", "one.md",
            "git", "mismatch",
        )
        second = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "index.root", "two.md",
            "git", "mismatch",
        )
        self.assertNotEqual(first.as_failure().key, second.as_failure().key)

    def test_pointer_is_part_of_blob_sha256_field_identity(self):
        first = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "/one:digest", "one.md",
            "sha256", "mismatch",
        )
        second = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "/two:digest", "one.md",
            "sha256", "mismatch",
        )
        self.assertNotEqual(first.as_failure().key, second.as_failure().key)

    def test_failure_conversion_uses_shared_checker_namespace(self):
        finding = checker.Finding(
            "MISMATCH", "A/manifest.yaml", "index.root", "README.md",
            "git", "evidence",
        )
        expected = make_failure_key(
            "manifest-blob-pins",
            "MISMATCH",
            "A/manifest.yaml",
            "index.root",
            "README.md",
            "git",
        )
        self.assertEqual(finding.as_failure().key, expected)

    def test_add_finding_appends_one_structured_record(self):
        findings = []
        checker.add_finding(
            findings,
            "PATH_MISSING",
            "A/manifest.yaml",
            "index.root",
            "README.md",
            "git",
            "missing",
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].violation_type, "PATH_MISSING")
        self.assertEqual(findings[0].path, "README.md")

    def test_failure_set_error_is_imported_from_shared_module(self):
        self.assertTrue(issubclass(FailureSetError, Exception))

    def test_non_ancestor_repin_is_recorded_as_violation(self):
        findings = []
        record = checker.Finding(
            "NON_ANCESTOR_REPIN",
            "A/manifest.yaml",
            "index.root",
            "README.md",
            "git",
            "repin is not an ancestor",
        )
        findings.append(record)
        failure = findings[0].as_failure()
        self.assertEqual(failure.key, record.as_failure().key)
        self.assertEqual(record.violation_type, "NON_ANCESTOR_REPIN")


class DifferentialCliTests(unittest.TestCase):
    def test_diff_base_requires_commit(self):
        with mock.patch.object(
            checker.argparse.ArgumentParser,
            "parse_args",
            side_effect=SystemExit(2),
        ):
            with self.assertRaises(SystemExit):
                checker.main(["--diff-base", "HEAD~1"])

    def test_diff_and_allow_missing_ledger_are_rejected(self):
        with self.assertRaises(SystemExit) as raised:
            checker.main([
                "--commit", "HEAD",
                "--diff-base", "HEAD~1",
                "--allow-missing-ledger",
            ])
        self.assertEqual(raised.exception.code, 2)

    def test_diff_failure_set_error_returns_two(self):
        with mock.patch.object(
            checker.Git, "resolve_commit",
            side_effect=["a" * 40, "b" * 40],
        ), mock.patch.object(
            checker, "scan_failure_set",
            side_effect=FailureSetError("duplicate key"),
        ):
            status = checker.diff_failure_sets(Path("."), "base", "candidate")
        self.assertEqual(status, 2) if status == 2 else self.fail(
            "FailureSetError must propagate to main for exit code 2"
        )

    def test_new_findings_return_one(self):
        failure = Failure(
            make_failure_key(
                "manifest-blob-pins", "MISMATCH",
                "A/manifest.yaml", "index.root", "README.md", "git",
            ),
            "new mismatch",
        )
        with mock.patch.object(
            checker.Git, "resolve_commit",
            side_effect=["a" * 40, "b" * 40],
        ), mock.patch.object(
            checker, "scan_failure_set",
            side_effect=[[], [failure]],
        ), mock.patch.object(
            checker, "compare_failure_sets",
            return_value=[failure],
        ):
            self.assertEqual(
                checker.diff_failure_sets(Path("."), "base", "candidate"),
                1,
            )

    def test_no_new_findings_return_zero(self):
        with mock.patch.object(
            checker.Git, "resolve_commit",
            side_effect=["a" * 40, "b" * 40],
        ), mock.patch.object(
            checker, "scan_failure_set",
            side_effect=[[], []],
        ), mock.patch.object(
            checker, "compare_failure_sets",
            return_value=[],
        ):
            self.assertEqual(
                checker.diff_failure_sets(Path("."), "base", "candidate"),
                0,
            )

    def test_incomplete_scan_does_not_return_clean_failure_set(self):
        with mock.patch.object(
            checker, "verify", return_value=2
        ):
            with self.assertRaises(checker.Incomplete):
                checker.scan_failure_set(Path("."), "HEAD")


if __name__ == "__main__":
    unittest.main()
``
