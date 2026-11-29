"""skill_yonlendirici testleri. Calistir: python3 -m unittest test_skill_yonlendirici (scripts klasorunde)."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BETIK = Path(__file__).resolve().parent / "skill_yonlendirici.py"
sys.path.insert(0, str(BETIK.parent))
from skill_yonlendirici import eslesen_skiller  # noqa: E402


def calistir(harness, veri):
    sonuc = subprocess.run([sys.executable, str(BETIK), "--harness", harness], input=json.dumps(veri),
                           capture_output=True, text=True, timeout=10, env={**os.environ, "HOME": tempfile.gettempdir()})
    return json.loads(sonuc.stdout)


class EslesmeTesti(unittest.TestCase):
    def test_hata(self):
        self.assertIn("systematic-debugging", eslesen_skiller("uygulama açılmıyor hata veriyor")[0])

    def test_buyuk_harf(self):
        self.assertIn("systematic-debugging", eslesen_skiller("UYGULAMA ÇALIŞMIYOR")[0])

    def test_arayuz(self):
        skiller = eslesen_skiller("ana ekran tasarımını güzelleştir")[0]
        self.assertIn("ozgun-is", skiller)
        self.assertIn("frontend-design", skiller)

    def test_guvenlik(self):
        self.assertIn("security-audit", eslesen_skiller("uygulama için güvenlik denetimi yap")[0])

    def test_eylem_dogrulama(self):
        self.assertIn("verification-before-completion", eslesen_skiller("şu dosyayı düzelt")[0])

    def test_apk_derleme_degil(self):
        self.assertNotIn("firebase-apk-scanner", eslesen_skiller("apk derle ve telefona at")[0])

    def test_apk_tarama(self):
        self.assertIn("firebase-apk-scanner", eslesen_skiller("apk dosyasını güvenlik için tara")[0])

    def test_ekip_bilgi_degil(self):
        self.assertNotIn("ai-ekibi", eslesen_skiller("codex ve claude aboneliklerim şu an kapalı")[0])

    def test_ekip_istek(self):
        self.assertIn("ai-ekibi", eslesen_skiller("bunu codex'e yaptır")[0])

    def test_android_anr(self):
        self.assertIn("anr-audit-and-fix", eslesen_skiller("android uygulama açılınca donuyor")[0])

    def test_android_izin(self):
        self.assertIn("android-permissions-security", eslesen_skiller("android uygulamasının izin güvenliğine bak")[0])

    def test_humanizer(self):
        self.assertIn("ste80-humanizer", eslesen_skiller("bu raporu yapay zeka kokmasın, sadeleştir")[0])

    def test_diyagram(self):
        self.assertIn("stack-diagram", eslesen_skiller("sunucu için mimari diyagram çiz")[0])

    def test_sohbet_bos(self):
        self.assertEqual(eslesen_skiller("bugün hava nasıl")[0], [])

    def test_en_cok(self):
        skiller = eslesen_skiller("docker hata veriyor, arayüz tasarım sunum makale python codex ile düzelt")[0]
        self.assertLessEqual(len(skiller), 5)


class HookTesti(unittest.TestCase):
    def test_claude(self):
        cikti = calistir("claude", {"prompt": "login ekranı çöküyor, düzelt"})
        metin = cikti["hookSpecificOutput"]["additionalContext"]
        self.assertIn("systematic-debugging", metin)
        self.assertIn("Skill aracıyla", metin)

    def test_codex_yol(self):
        cikti = calistir("codex", {"prompt": "yeni özellik için plan yaz"})
        self.assertIn("~/.codex/skills/brainstorming/SKILL.md", cikti["hookSpecificOutput"]["additionalContext"])

    def test_esleme_yok(self):
        self.assertEqual(calistir("claude", {"prompt": "teşekkürler"}), {})

    def test_bozuk_girdi(self):
        sonuc = subprocess.run([sys.executable, str(BETIK), "--harness", "claude"], input="bozuk{",
                               capture_output=True, text=True, timeout=10)
        self.assertEqual(sonuc.stdout.strip(), "{}")

    def test_agy_transcript(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as dosya:
            dosya.write(json.dumps({"source": "USER_EXPLICIT", "content":
                                    "<USER_REQUEST>\nsunum hazırla\n</USER_REQUEST>\n<ADDITIONAL_METADATA>x</ADDITIONAL_METADATA>"}) + "\n")
        cikti = calistir("antigravity", {"invocationNum": 0, "transcriptPath": dosya.name})
        os.unlink(dosya.name)
        metin = cikti["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("frontend-slides", metin)

    def test_agy_ara_tur(self):
        self.assertEqual(calistir("antigravity", {"invocationNum": 2, "transcriptPath": "/yok"}), {})


if __name__ == "__main__":
    unittest.main()
