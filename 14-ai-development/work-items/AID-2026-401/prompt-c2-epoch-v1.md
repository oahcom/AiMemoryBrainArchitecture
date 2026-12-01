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
        - "14-ai-development/work-items/AID-2026-401/manifest.yaml"
      revocation: null
    evidence_verification:
      verification_status: Unverified
      last_verified_date: "2026-12-01"
      last_verification_note: "This is the executed prompt snapshot associated with the authorization epoch correction in PR #1961. The complete-file SHA-256 and byte count must be calculated from the final saved bytes and pinned in the AID manifest. Original prompt transmission provenance remains NOT_VERIFIED."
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
    canonical_scope: "Executed prompt snapshot for the authorization epoch correction under AID-2026-401, PR #1961."
    canonical_scope_id: "ai-development/aid-2026-401-prompt-c2-epoch-v1"
    canonical_scope_keywords:
      - "AID-2026-401"
      - "PR #1961"
      - "authorization epoch"
      - "permission_epoch"
      - "high-watermark"
      - "executed prompt"
    canonical_conflict_status: None
    canonical_conflict_resolution: null
    normative_status: Informative
  bilingual_counterpart:
    source: null
    en: null
    zh-CN: null
  steward: "Architecture Governance"
---
浣犳槸鏈粨锛坥ahcom/AiMemoryBrainArchitecture锛孯ust workspace锛夌殑瀹炵幇浣滆€呫€傛垜璐熻矗鍙栬瘉锛屼綘璐熻矗鍑轰唬鐮佷笌 PR 鏂囨湰銆傜姝㈡柊澧?ADR銆佺姝㈡敼 CI/娌荤悊鑴氭湰/INDEX/宸ヤ綔椤圭櫥璁般€傚彧鍏佽鏀?crates/memory-authorization銆乧rates/bmcp-protocol銆乧rates/bmcp-server锛屽崟 PR 鈮?400 琛屻€?
## 1. 宸叉牳瀹炵殑浜嬪疄锛堜笉瑕侀噸鏂版€€鐤戯紝鐩存帴鐢級

### A. 宸茬‘璁ゅ亸宸紙闇€鏀逛唬鐮侊級
ADR锛歚14-ai-development/adr/OWNER-DECISION-AUTHORIZATION-TYPE-STATE-001.md`锛圓pproved / Normative锛?- D7 鍘熸枃锛堢 123 琛岋級锛氣€淎 protected storage write MUST receive a decision bound to `principal`, `operation`, `scope_set`, `epoch` and `decision_ref`, and MUST verify that binding against the resource and operation it is about to perform. ... When the decision source is unavailable, a protected write MUST fail closed rather than proceed on the caller's declared scope.鈥?- 鐩稿叧锛歚OWNER-RULING-AUTHORIZATION-PRESENCE-GATE-025.md` 绗?56 琛岋細鈥渀Placeholder` satisfies the presence gate ... MUST reject `Absent`鈥濓紱浠ュ強绗?111 琛屸€渕issing or invalid I authorization reference prevents publication鈥濄€?
浠ｇ爜锛歚crates/memory-authorization/src/lib.rs`
```rust
// 绗?645-650 琛?    // 8. Check the authoritative epoch high-watermark.
    let high_watermark = authority.permission_epoch_high_watermark(&capability.principal)?;

    if capability.permission_epoch < high_watermark {
        return Err(AuthorizationError::EpochStale);
    }
```
闂锛氬彧鎷掔粷 `epoch < high_watermark`銆傚綋 capability 鐨?`permission_epoch` **澶т簬** authority 鐨?high-watermark锛堜緥濡?999 vs 5锛屼吉閫?瓒呭墠/閿欏煙 decision锛夋椂锛岀粦瀹氭病鏈夎楠岃瘉鍗寸洿鎺ユ斁琛?鈥斺€?杩欐槸 fail-open 璺緞锛屼笌 D7鈥淢UST verify that binding鈥濆拰 025 鐨?fail-closed 瑕佹眰鐩稿弽銆俙AuthorizationError` 鐜版湁鍙樹綋锛堢 23-38 琛岋級锛歚MissingDecision, Denied, Indeterminate, ScopeNotGranted, PrincipalMismatch, OperationMismatch, ResourceMismatch, AudienceMismatch, EpochStale, DecisionExpired, DecisionRevoked, ReplayDetected, AuthorityUnavailable`銆傞粯璁ゅ疄鐜?`UnavailableAuthorizationAuthority` 鍏ㄩ儴杩斿洖 `AuthorityUnavailable`锛坒ail closed锛夈€?
璇风粰鍑烘渶灏忎慨澶嶏細currency 蹇呴』鏄€滅瓑浜?high-watermark鈥濇墠鏀捐锛屽叾浣欙紙浣庝簬鎴栭珮浜庯級涓€寰嬫嫆缁濓紱閿欒琛ㄨ揪璇蜂綘鍦ㄢ€滃鐢?EpochStale + 鏂囨。娉ㄩ噴鈥濅笌鈥滄柊澧炲彉浣擄紙濡?EpochNotCurrent锛夆€濅箣闂撮€変竴涓苟璇存槑鐞嗙敱銆傝姹傦細涓嶆敼鍙樼幇鏈?22 涓祴璇曠殑璇箟锛屼笉寮曞叆鏂颁緷璧栥€?
### B. 宸叉牳瀹炰竴鑷达紙涓嶈鏀癸級
1. `OWNER-RULING-ATTESTOR-ISSUER-SEPARATION-031.md` 搂7.4锛堢 344-349 琛岋級锛氫袱涓?issuer 鏍囪瘑锛宒ecision 鐢?`i-owner-proxy/dev-baseline-v1`锛宎ttestation 鐢?`i-attestor-proxy/dev-baseline-v1`銆備唬鐮侊細`crates/memory-domain/src/authorization.rs:192` 鍦?`AuthorizationDecisionRef::from_issued_data` 鐨勬瀯閫犳湡鏍￠獙 issuer锛宍memory-authorization` 鐨?`AuthorizationDecisionRef` 鍙兘缁忚鏋勯€犲櫒浜х敓 鈫?鑱岃矗鍒嗙鐢辨瀯閫犳湡涓嶅彉寮忓己鍒讹紝涓嶆槸鈥滆皟鐢ㄦ柟鑷鈥濄€傚垽瀹氾細CONSISTENT銆?2. `OWNER-RULING-AUTHORIZATION-PRESENCE-GATE-025.md` 鐨?presence gate 鍦?memory-authorization 鐨勫搴旂墿鏄?`MissingDecision`锛坄capability.decision_ref.data().is_none()` 鈫?绗?599-601 琛岋紱`validate_optional_capability(None)` 鈫?绗?692 琛岋級銆侫bsent/Pending 閮芥棤 data 鈫?鎷掔粷銆傚垽瀹氾細CONSISTENT锛坒ail-closed锛夈€?3. `OWNER-DECISION-BMCP-MCP-DISPATCH-001.md`锛圓pproved / Normative锛壜? 鍐荤粨鈥滄伆濂芥柊澧炰竴涓?MCP 宸ュ叿 `validate_bmcp_message`锛屽弬鏁?`{"message": <object>}`锛宒ispatch key 鏄璞″唴鐨?`message_type`鈥濓紝搂3.2 瑙勫畾鍥涚杩斿洖淇″皝锛屄? 缁欏嚭 7 鏉￠獙鏀舵爣鍑嗐€傜幇鐘?`crates/bmcp-server/src/lib.rs` 鐨?`tools_catalog()` 鍙湁 `validate_applied_delivery_evidence` / `digest_applied_delivery_evidence` 涓や釜宸ュ叿锛沗tools/call` 鏈煡宸ュ叿鍚嶈繑鍥?`-32602`锛堢 410 琛岋級锛屾湭鐭?method 杩斿洖 `-32601`锛堢 346-350 琛岋級銆傚垽瀹氾細UNIMPLEMENTED锛堣 ADR 搂5 鏄庤鈥淒oes not implement anything鈥濓紝涓?搂6 鏄庤鈥渘one is satisfied by this document鈥濓紝鍥犳涓嶆槸鈥滄枃妗ｈ宸插疄鐜般€佷唬鐮佹病瀹炵幇鈥濈殑鍋忓樊锛涙湰杞笉鏀瑰畠锛屽彧鍦ㄦ姤鍛婇噷鍐欌€滄湭瀹炵幇锛岄渶涓撻棬宸ヤ綔椤光€濓紝涓嶆柊澧?ADR銆佷笉鏂板宸ュ叿锛夈€?4. `ARCH-DECISION-CEDAR-PDP-001.md` 鐘舵€?Draft / Informative锛屽喅绛栨槸 DEFER锛屼粨搴撳唴娌℃湁浠讳綍 Cedar 渚濊禆鎴?adapter锛坄crates/` 鏃?cedar 寮曠敤锛夈€傚垽瀹氾細UNVERIFIABLE/NOT-IMPLEMENTED-BUT-CONSISTENT锛堟枃妗ｈ嚜宸卞氨鏄€滄湭閲囩撼鈥濓級銆傛湰杞笉鍔ㄣ€?
## 2. 闇€瑕佷綘浜у嚭鐨勫唴瀹癸紙涓ユ牸鎸夊潡杈撳嚭锛屽潡涔嬮棿鐢?`=== BLOCK n ===` 鍒嗛殧锛?
=== BLOCK 1 ===
鍋忓樊鍒ゅ畾琛細5 涓?ADR 鍚勪竴琛岋紝鍒楋細ADR | 鍒ゅ畾锛圕ONFIRMED_DRIFT / CONSISTENT / UNIMPLEMENTED / UNVERIFIABLE锛墊 淇褰掑睘锛堟敼浠ｇ爜 / 鏀规枃妗?/ 鏈疆涓嶆敼+鐞嗙敱锛夈€傚彧鍐欑粨璁猴紝涓嶈澶嶈堪銆?
=== BLOCK 2 ===
`crates/memory-authorization/src/lib.rs` 鐨勭簿纭ˉ涓侊細缁欏嚭 old 鐗囨涓?new 鐗囨锛堝惈涓婁笅鏂?3 琛岋級锛屼互鍙婏紙鑻ヤ綘閫夋柊澧為敊璇彉浣擄級`AuthorizationError` 鏋氫妇鐨勫畬鏁存柊鏂囨湰銆傚繀椤昏兘鐩存帴钀藉埌鏂囦欢涓娿€?
=== BLOCK 3 ===
鏂板 Rust 娴嬭瘯鐨?*瀹屾暣鍑芥暟鏂囨湰**锛堟斁鍦?`mod tests` 鍐咃級锛岃嚦灏戜袱鏉★細
- 璐熷悜锛歝apability epoch 楂樹簬 authority high-watermark 鈫?蹇呴』琚嫆缁濓紙褰撳墠瀹炵幇浼氳繑鍥?Ok锛岃繖鏉℃祴璇曞湪淇鍓嶅繀椤诲け璐ワ級锛?- 璐熷悜鎴栨鍚戣ˉ鍏咃細authority 鐨?high-watermark 涓嶅彲寰楋紙`AuthorityUnavailable`锛夆啋 鎷掔粷锛堣嫢宸插瓨鍦ㄧ瓑浠锋祴璇曞垯鏀逛负 epoch 杈圭晫绛夊€?浣庝簬涓ょ鎯呭舰鍚勪竴鏉★紝娉ㄦ槑鐞嗙敱锛夈€?娴嬭瘯椋庢牸瀵归綈鐜版湁锛歚TestAuthority`銆乣capability(...)`銆乣target(...)`銆乣scopes(...)`銆乣principal()` 绛夎緟鍔╁嚱鏁板凡瀛樺湪锛岀洿鎺ュ鐢紱鏂█鐢?`assert_eq!(validate(...), Err(...))`銆?
=== BLOCK 4 ===
PR 鏍囬锛堣嫳鏂囷紝鈮?2 瀛楃锛宍fix(authz):` 鍓嶇紑锛変笌 PR 姝ｆ枃锛堜腑鏂囦负涓伙紝鍙洿鎺ョ矘璐?GitHub锛夈€傛鏂囧繀椤诲寘鍚細
- `## Work item and traceability`锛歐ork Item ID: NONE锛汻elated issue(s): NONE锛汚I-assisted work: YES锛汼ession evidence reference(s): 鍐?`N/A 鈥?work item registration intentionally out of scope for this batch`锛堟湰鎵规琚槑浠ょ姝㈡柊寮€宸ヤ綔椤圭櫥璁?PR锛屽瀹炲０鏄庯紝涓嶄吉閫犺瘉鎹矾寰勶級锛涗繚鐣?per-Issue 琛ㄥご涓庡垎闅旇銆佹棤鏁版嵁琛岋紱Related PR(s): NONE锛涘叾浣欏瓧娈靛瀹炲～ `NOT_ASSIGNED`銆?- `## Change`锛歄bjective / Scope and non-goals / Changed paths / Base branch + exact base SHA锛堝啓 `<BASE_SHA>`锛? Head branch + exact Head SHA锛堝啓 `<HEAD_SHA>`锛? Why this is a distinct integration unit銆?- `## Decisions and authority`锛氬嬀閫?UNRESOLVED 涔嬪鐨勫摢涓€椤圭敱浣犲垽鏂紝骞跺紩鐢ㄤ笂闈?ADR 鐨?`file:line` 涓?`approved_version`銆?- `## Verification`锛歚Exact tested Head SHA: <HEAD_SHA>`锛孋ommands 涓€琛屽啓 `cargo test -p memory-authorization` 涓?`cargo clippy -p memory-authorization -- -D warnings`锛岀粨鏋滅敤 `<TEST_OUTPUT>` / `<CLIPPY_OUTPUT>` 鍗犱綅锛堟垜浼氱敤鐪熷疄杈撳嚭鏇挎崲锛夈€侰hecks NOT RUN 瑕佸瀹炲垪鍑恒€?- `## Review independence`銆乣## Bilingual documentation`锛堝啓 Not applicable锛氭棤鏂囨。鍙樻洿锛夈€乣## Merge decision`銆乣## Closeout` 鍚勫瓧娈靛瀹炲～銆?- 涓€鍙モ€滄湰 PR 鍙敼浠ｇ爜涓庢祴璇曪紝涓嶆敼 ADR/CI/娌荤悊鑴氭湰/INDEX鈥濓紝浠ュ強涓€鍙ユ湭瀹炵幇椤硅鏄庯紙BMCP dispatch 宸ュ叿銆丆edar PDP 涓嶅睘鏈?PR锛夈€?
=== BLOCK 5 ===
缁?reviewer 鐨?3 鏉¤嚜妫€娓呭崟锛堟瘡鏉′竴琛岋紝鎸囧悜鍏蜂綋琛屽彿锛夛紝璇存槑杩欐淇涓轰粈涔堟槸 fail-closed 鑰屼笉鏄斁瀹姐€?
## 3. 绾︽潫
- 涓嶅緱鏀瑰姩 `tests/` 鐩綍涔嬪鐨勬枃浠讹紙闄?`src/lib.rs`锛夈€備笉寰楁敼 Cargo.toml銆備笉寰楀紩鍏ヤ緷璧栥€?- 涓嶅緱浣跨敤 `#[ignore]`銆乣todo!()`銆乣unimplemented!()`銆?- 鏂█蹇呴』鑳藉湪淇鍓嶅け璐ャ€佷慨澶嶅悗閫氳繃锛堣礋鍚戞祴璇曠殑鎰忎箟锛夈€?- 涓嶈杈撳嚭涓庢湰浠诲姟鏃犲叧鐨勫缓璁€?