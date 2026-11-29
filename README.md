# agent-crew-skills

[English](#english) · [Türkçe](#türkçe)

---

## English

Four skills, hook scripts, and a stdlib process supervisor for running **Claude Code**, **OpenAI Codex CLI**, and **Google Antigravity (`agy`)** as a coordinated local crew on Linux/POSIX.

> **Language note:** The skill files (`SKILL.md`, `references/`, `evals/`, and script comments/keywords) are written in **Turkish** to preserve exact phrasing from production use. Claude, Codex, and Gemini follow Turkish instructions natively regardless of the language you speak with them, or you can adapt the keyword table in `skill_kurallari.py` to your own language.

### Why this exists: real multi-agent failure modes

| Failure mode | What goes wrong in practice | Guardrail in this repo |
|---|---|---|
| **Leader drift** | You tell the main session "orchestrate, don't write code"; after two delegations it starts editing source files itself and bloats its context. | `lider_bekci.py` (`PreToolUse` hook) blocks `Edit`/`Write` by the main Claude session outside allowed report/plan paths while leaving subagents (`agent_id` set) free. |
| **Silent headless `auto-denied` (`rc=0`)** | `agy -p` without `--settings` permission allowlists denies `read_file`, prints a 300-byte notice, and exits `0`. Naive callers treat `rc=0` as success. | `ai-ekibi` documents explicit allowlist templates and treats empty or `auto-denied` logs as failed runs (`evals/06-agy-izin-listesi.md`). |
| **CLI flag & stdin traps** | Passing `--print-timeout` after `-p` in `agy` turns the flag into prompt text; leaving stdin open hangs `codex exec` and `agy`. | Verified invocation templates with `< /dev/null` and strict flag ordering (`evals/03-agy-timeout.md`). |
| **Quota exhaustion mid-run** | A leader at 98% 5-hour usage spawns three more subagents on the same provider and hits a wall mid-task. | Mandatory quota gate before every subagent call (`evals/01-kota-kapisi.md`): shift above 80%, hand off above 95%. |
| **Concurrent file clobbering & orphan processes** | Two background agents edit the same file, or a timed-out CLI leaves child processes running. | Mandatory lane card (`OWNS` / `DO-NOT-TOUCH`), plus `filo.py` process-group supervision (`SIGTERM` then `SIGKILL`, atomic JSON state, PID-reuse check via `/proc/<pid>/stat`). |
| **Skills installed but never opened** | Agents ignore half of your installed quality skills unless reminded on the turn where they matter. | `skill_yonlendirici.py` matches user prompts against `skill_kurallari.py` and injects only the relevant 1-4 skills at turn start. |

### Included skills

| Skill | Path | Purpose |
|---|---|---|
| `ai-ekibi` | `skills/ai-ekibi/` | Cross-agent invocation (`claude`, `codex exec`, `agy -p`), headless permission allowlists, privacy boundaries, no authority laundering across sandboxes. |
| `ajan-orkestrasyonu` | `skills/ajan-orkestrasyonu/` | Team-leader workflow, lane cards, independent fresh-context verification, multi-model referee flow, `filo.py` supervisor, `lider_bekci.py` hook, and 6 regression eval cases (`evals/`). |
| `skill-yonetimi` | `skills/skill-yonetimi/` | Task-to-skill routing table, `skill-dagit` symlink distributor, `skill_yonlendirici.py` prompt router hook, `skill_olcum.py` session-log telemetry, and GitHub skill quarantine/audit checklist. |
| `ozgun-is` | `skills/ozgun-is/` | Anti-AI-slop workflow for UI, slides, posters, and prose: 3 real-world inspirations, 1 signature decision, hard constraints, and a fresh-agent slop checklist. |

### Installation

1. **Copy skills to a shared directory and symlink to each installed agent:**

```bash
git clone https://github.com/gok8lp/agent-crew-skills.git
mkdir -p ~/.agents/skills
cp -r agent-crew-skills/skills/* ~/.agents/skills/

# Preview symlink changes without modifying anything:
~/.agents/skills/skill-yonetimi/scripts/skill-dagit --kontrol

# Create symlinks into ~/.claude/skills, ~/.codex/skills, ~/.gemini/config/skills
# (targets whose parent directory does not exist are skipped automatically):
~/.agents/skills/skill-yonetimi/scripts/skill-dagit
```

2. **Environment variables (optional):**

| Variable | Script | Default | Description |
|---|---|---|---|
| `AGENT_SKILLS_DIR` | `skill-dagit` | `$HOME/.agents/skills` | Canonical source folder containing skill directories. |
| `AGENT_SKILL_TARGETS` | `skill-dagit` | `$HOME/.claude/skills $HOME/.codex/skills $HOME/.gemini/config/skills` | Space-separated target directories to receive symlinks. |
| `LIDER_IZINLI_YOLLAR` | `lider_bekci.py` | `/raporlar/:/reports/:/planlar/:/plans/:/.claude/projects/:/tmp/:/scratchpad/` | Colon-separated path substrings the leader session may still edit while leader mode is active. |
| `CLAUDE_EK_PROFILLER` | `skill_olcum.py` | *(empty)* | Colon-separated extra `CLAUDE_CONFIG_DIR` roots (e.g. `~/.claude-work`) to include in usage counts. |

3. **Wire optional hooks:**

- **Claude Code (`~/.claude/settings.json`):** add `skill_yonlendirici.py --harness claude` and `lider_bekci.py` under `UserPromptSubmit`, plus `lider_bekci.py` under `PreToolUse` (matcher `Edit|Write|NotebookEdit`).
- **Codex CLI (`~/.codex/hooks.json`):** add `skill_yonlendirici.py --harness codex` under `UserPromptSubmit` (approve hooks once in an interactive `codex` session).
- **Antigravity (`~/.gemini/antigravity/hooks.json` or plugin hook config):** add `skill_yonlendirici.py --harness antigravity` under `PreInvocation`.

4. **Bring your own quota command (`ai-limitler`):**

`ai-ekibi` and `ajan-orkestrasyonu` reference a quota CLI named `ai-limitler` (`ai-limitler --sec basit|orta|ust|gorsel|ekip`). That script is specific to local subscription scraping and is intentionally not included here. Replace `ai-limitler` with your own usage checker, or follow the manual fallback documented in `ajan-orkestrasyonu` §2 (inspect `/usage` or provider usage pages; treat unreadable providers as full).

### External skill packages referenced in `skill-yonetimi`

`skills/skill-yonetimi/SKILL.md` maps common engineering tasks to open-source skill collections. Install only the ones you use (after running the quarantine grep check in `skill-yonetimi`) or remove unused rows from the table and `skill_kurallari.py`:

- [`obra/superpowers`](https://github.com/obra/superpowers) (`brainstorming`, `writing-plans`, `executing-plans`, `subagent-driven-development`, `dispatching-parallel-agents`, `systematic-debugging`, `test-driven-development`, `verification-before-completion`, `requesting-code-review`, `receiving-code-review`)
- [`anthropics/skills`](https://github.com/anthropics/skills) (`frontend-design`, `webapp-testing`, `mcp-builder`)
- [`trailofbits/skills`](https://github.com/trailofbits/skills) (`differential-review`, `static-analysis-semgrep`, `supply-chain-risk-auditor`, `firebase-apk-scanner`, `rust-review`, `modern-python`)
- [`android/skills`](https://github.com/android/skills) (`testing-setup`, `anr-audit-and-fix`, `r8-analyzer`, `jetpack-compose-performance`, `android-permissions-security`, `android-intent-security`)
- [`cloudflare/security-audit-skill`](https://github.com/cloudflare/security-audit-skill) (`security-audit`)
- [`zarazhangrui/frontend-slides`](https://github.com/zarazhangrui/frontend-slides) (`frontend-slides`)
- [`K-Dense-AI/claude-scientific-skills`](https://github.com/K-Dense-AI/claude-scientific-skills) (`scientific-writing`)
- [`Dodaios/ste80-humanizer`](https://github.com/Dodaios/ste80-humanizer) (`ste80-humanizer`)
- [`caru-ini/stack-diagram`](https://github.com/caru-ini/stack-diagram) (`stack-diagram`)

### Running tests

Zero third-party dependencies (Python 3 standard library only):

```bash
python3 skills/ajan-orkestrasyonu/scripts/test_filo.py
python3 -m unittest discover -s skills/skill-yonetimi/scripts -p 'test_*.py' -v
```

---

## Türkçe

Aynı Linux/POSIX makinede **Claude Code**, **OpenAI Codex CLI** ve **Google Antigravity (`agy`)** ajanlarını ortak kurallarla çalıştırmak için 4 skill, hook betikleri ve yalnızca Python 3 standart kütüphanesiyle yazılmış süreç gözeticisi.

### Hangi gerçek sorunları çözer?

| Sorun | Pratikte ne oluyor? | Bu depodaki çözüm |
|---|---|---|
| **Liderin koda kayması** | "Sen lidersin, işi alt ajanlara dağıt" denilen ana oturum birkaç adımdan sonra dosyaları kendisi düzenlemeye başlar, bağlamı şişer. | `lider_bekci.py` (`PreToolUse` hook'u), lider modu açıkken ana Claude oturumunun izinli rapor/plan klasörleri dışında `Edit`/`Write` yapmasını mekanik olarak engeller; alt ajanlar (`agent_id` dolu) serbesttir. |
| **Headless modda sessiz `auto-denied` (`rc=0`)** | `agy -p` çağrısına `--settings` izin listesi verilmezse `read_file` reddedilir, 300 baytlık uyarı basılır ve `rc=0` döner; çağıran iş başarılı sanır. | `ai-ekibi` açık izin şablonlarını tanımlar; boş ya da `auto-denied` içeren çıktıyı başarısız sayar (`evals/06-agy-izin-listesi.md`). |
| **Bayrak sırası ve açık stdin tuzakları** | `agy`'de `--print-timeout` bayrağı `-p`'den sonra yazılırsa prompt metni sanılır; stdin kapatılmazsa `codex exec` ve `agy` asılı kalır. | `< /dev/null` ve doğrulanmış bayrak sırasıyla çağrı şablonları (`evals/03-agy-timeout.md`). |
| **İş ortasında kota bitmesi** | 5 saatlik kotası %98'de olan lider aynı sağlayıcıda üç alt ajan daha açıp yarı yolda kalır. | Her alt ajan çağrısından önce zorunlu kota kapısı (`evals/01-kota-kapisi.md`): %80 üstünde başka sağlayıcıya kaydır, %95 üstünde devir notuyla devret. |
| **Aynı dosyaya iki yazıcı ve yetim süreçler** | İki arka plan ajanı aynı dosyayı ezer ya da zaman aşımına uğrayan CLI alt süreçlerini açık bırakır. | Zorunlu lane kartı (`OWNS` / `DO-NOT-TOUCH`) ve süreç grubunu yöneten `filo.py` (`SIGTERM` → `SIGKILL`, atomik JSON durum dosyası, `/proc/<pid>/stat` ile PID tekrar kullanımı kontrolü). |
| **Kurulu skill'lerin açılmaması** | Kalite skill'leri kurulu olsa da ajanlar ilgili turda hatırlatılmazsa kendi varsayılan davranışına döner. | `skill_yonlendirici.py`, kullanıcı mesajını `skill_kurallari.py` ile eşleştirip turun başında yalnız ilgili 1-4 skill'i bağlama ekler. |

### İçindekiler

| Skill | Yol | Ne işe yarar? |
|---|---|---|
| `ai-ekibi` | `skills/ai-ekibi/` | Ajanların birbirini çağırma komutları (`claude`, `codex exec`, `agy -p`), headless izin listeleri, gizlilik ve yetki aklamama kuralları. |
| `ajan-orkestrasyonu` | `skills/ajan-orkestrasyonu/` | Ekip lideri akışı, lane kartları, taze bağlamlı bağımsız kontrol, çok modelli hakem akışı, `filo.py` gözeticisi, `lider_bekci.py` hook'u ve 6 sabit değerlendirme vakası (`evals/`). |
| `skill-yonetimi` | `skills/skill-yonetimi/` | İş → skill tablosu, `skill-dagit` symlink dağıtıcısı, `skill_yonlendirici.py` otomatik yönlendirme hook'u, `skill_olcum.py` kullanım ölçümü ve GitHub skill karantina/inceleme akışı. |
| `ozgun-is` | `skills/ozgun-is/` | Arayüz, sunum, poster ve metin işlerinde jenerik "AI slop" çıktıyı önleyen akış: 3 gerçek dünya esin kaynağı, 1 imza karar, açık kısıt ve bağımsız slop denetim listesi. |

### Kurulum

1. **Skill'leri ortak bir klasöre kopyala ve kurulu ajanlara dağıt:**

```bash
git clone https://github.com/gok8lp/agent-crew-skills.git
mkdir -p ~/.agents/skills
cp -r agent-crew-skills/skills/* ~/.agents/skills/

# Hiçbir şeyi değiştirmeden eksik/kırık bağları kontrol et:
~/.agents/skills/skill-yonetimi/scripts/skill-dagit --kontrol

# Kurulu ajanların (~/.claude/skills, ~/.codex/skills, ~/.gemini/config/skills) bağlarını kur:
~/.agents/skills/skill-yonetimi/scripts/skill-dagit
```

2. **Ortam değişkenleri (isteğe bağlı):**

| Değişken | Betik | Varsayılan | Açıklama |
|---|---|---|---|
| `AGENT_SKILLS_DIR` | `skill-dagit` | `$HOME/.agents/skills` | Skill klasörlerinin tutulduğu tek kaynak dizin. |
| `AGENT_SKILL_TARGETS` | `skill-dagit` | `$HOME/.claude/skills $HOME/.codex/skills $HOME/.gemini/config/skills` | Boşlukla ayrılmış symlink hedef dizinleri (üst dizini olmayan ajanlar otomatik atlanır). |
| `LIDER_IZINLI_YOLLAR` | `lider_bekci.py` | `/raporlar/:/reports/:/planlar/:/plans/:/.claude/projects/:/tmp/:/scratchpad/` | Lider modu açıkken ana ajanın düzenlemesine izin verilen, `:` ile ayrılmış yol parçaları. |
| `CLAUDE_EK_PROFILLER` | `skill_olcum.py` | *(boş)* | Ölçüme dahil edilecek ek `CLAUDE_CONFIG_DIR` kökleri (`:` ile ayrılmış). |

3. **Hook bağlantıları (isteğe bağlı):**

- **Claude Code (`~/.claude/settings.json`):** `UserPromptSubmit` altına `skill_yonlendirici.py --harness claude` ve `lider_bekci.py`; `PreToolUse` (`Edit|Write|NotebookEdit`) altına `lider_bekci.py` ekle.
- **Codex CLI (`~/.codex/hooks.json`):** `UserPromptSubmit` altına `skill_yonlendirici.py --harness codex` ekle (etkileşimli `codex` oturumunda bir kez onay gerekir).
- **Antigravity (`~/.gemini/antigravity/hooks.json` veya eklenti hook ayarı):** `PreInvocation` altına `skill_yonlendirici.py --harness antigravity` ekle.

4. **Kendi kota aracını bağla (`ai-limitler`):**

`ai-ekibi` ve `ajan-orkestrasyonu` içindeki örneklerde `ai-limitler` adlı bir kota betiği geçer. Bu betik kişisel abonelik oturumlarına bağlı olduğu için depoya dahil edilmedi. Yerine kendi kota betiğini bağlayabilir ya da `ajan-orkestrasyonu` §2'deki yedek kuralı (kullanım sayfalarını kontrol et; okunamayan sağlayıcıyı dolu say) uygulayabilirsin.

### Dış açık kaynak skill paketleri

`skills/skill-yonetimi/SKILL.md` tablosunda geçen üçüncü parti skill paketlerinin GitHub adresleri üstteki [İngilizce bölümde](#external-skill-packages-referenced-in-skill-yonetimi) listelenmiştir. Yalnız kullandıklarını (`skill-yonetimi` içindeki karantina taramasından geçirerek) kur; kullanmadıklarının satırlarını tablodan ve `skill_kurallari.py` dosyasından çıkar.

### Testleri çalıştırma

Dış paket gerektirmez (yalnız Python 3 standart kütüphanesi):

```bash
python3 skills/ajan-orkestrasyonu/scripts/test_filo.py
python3 -m unittest discover -s skills/skill-yonetimi/scripts -p 'test_*.py' -v
```

## License / Lisans

[MIT](LICENSE)
