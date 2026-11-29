#!/usr/bin/env python3
"""Skill yonlendirici hook'u: kullanici mesajina gore acilmasi gereken skill'leri baglama ekler.

Kullanim (hook komutu): skill_yonlendirici.py --harness claude|codex|antigravity
- claude / codex: UserPromptSubmit olayi; mesaj stdin JSON'undaki "prompt" alaninda.
- antigravity (agy): PreInvocation olayi; mesaj yok, transcriptPath'teki son USER satiri okunur.
Hicbir zaman hata vermez ve ajani durdurmaz: sorun olursa bos cikti basar.
Kayit: ~/.local/state/skill-yonlendirici/kayit.jsonl (zaman, ajan, eslesen skill; mesaj metni yazilmaz).
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_kurallari import DERLENMIS, DOGRULAMA, EYLEM  # noqa: E402

EN_COK_SKILL = 4
SON_OKUMA = 512 * 1024  # agy transcript'inin okunan son kismi (bayt)
KAYIT = Path.home() / ".local/state/skill-yonlendirici/kayit.jsonl"


def kucult(metin):
    """Turkce buyuk I/İ harflerini dogru kucultur."""
    return metin.replace("I", "ı").replace("İ", "i").lower()


def eslesen_skiller(mesaj):
    """Mesaja uyan skill'leri sirayla, tekrarsiz dondurur."""
    metin = kucult(mesaj)
    secilen, nedenler = [], []
    for _ad, desen, skiller, neden in DERLENMIS:
        if desen.search(metin):
            for skill in skiller:
                if skill not in secilen:
                    secilen.append(skill)
            nedenler.append(neden)
    secilen = secilen[:EN_COK_SKILL]
    if EYLEM.search(metin) and DOGRULAMA not in secilen:
        secilen.append(DOGRULAMA)
    return secilen, nedenler


def skill_yolu(harness, skill):
    """Codex ve agy skill'i dosyadan okur; Claude Skill araciyla acar."""
    if harness == "codex":
        return f"~/.codex/skills/{skill}/SKILL.md"
    if harness == "antigravity":
        return f"~/.gemini/config/skills/{skill}/SKILL.md"
    return skill


def mesaj_metni(harness, veri):
    if harness != "antigravity":
        prompt = veri.get("prompt")
        return prompt if isinstance(prompt, str) else ""
    if veri.get("invocationNum") != 0:
        return ""  # agy her arac turunda cagirir; yalniz turun basinda bak.
    return son_kullanici_mesaji(veri.get("transcriptPath"))


def son_kullanici_mesaji(yol):
    if not isinstance(yol, str) or not os.path.isfile(yol):
        return ""
    son = ""
    # Yalniz dosyanin sonunu oku: transcript buyudukce her mesajda tamamini taramak yavaslar.
    with open(yol, "rb") as dosya:
        dosya.seek(max(0, os.path.getsize(yol) - SON_OKUMA))
        satirlar = dosya.read().decode("utf-8", errors="ignore").splitlines()
    for satir in satirlar:
        if '"USER' not in satir:
            continue
        try:
            kayit = json.loads(satir)
        except ValueError:
            continue  # Kesilen ilk satir ya da bozuk kayit.
        if str(kayit.get("source", "")).upper().startswith("USER"):
            icerik = kayit.get("content")
            son = icerik if isinstance(icerik, str) else son
    # agy mesaji <USER_REQUEST> icinde tutar; ek bilgi blogu eslesmeyi bozmasin.
    if "<USER_REQUEST>" in son and "</USER_REQUEST>" in son:
        son = son.split("<USER_REQUEST>", 1)[1].split("</USER_REQUEST>", 1)[0]
    return son


def yonlendirme_metni(harness, skiller, nedenler):
    adlar = ", ".join(skill_yolu(harness, s) for s in skiller)
    nasil = "Skill aracıyla aç" if harness == "claude" else "dosyayı oku ve uygula"
    neden = "; ".join(dict.fromkeys(nedenler)) or "değişiklik var"
    return (f"Skill yönlendirici: bu istek için önce şu skill'leri {nasil}: {adlar}. "
            f"Neden: {neden}. Bu skill adlarını kullan (tablo adı değil). Uymuyorsa cevabında tek satırla nedenini yaz. "
            f"Tam tablo: skill-yonetimi.")


def cikti(harness, metin):
    if harness == "antigravity":
        return {"injectSteps": [{"systemMessage": {"systemMessage": metin}}]}
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": metin}}


def kaydet(harness, skiller):
    try:
        KAYIT.parent.mkdir(parents=True, exist_ok=True)
        with open(KAYIT, "a", encoding="utf-8") as dosya:
            dosya.write(json.dumps({"t": int(time.time()), "ajan": harness, "skiller": skiller}) + "\n")
    except OSError:
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--harness", choices=("claude", "codex", "antigravity"), required=True)
    args = parser.parse_args()
    try:
        veri = json.loads(sys.stdin.read() or "{}")
        mesaj = mesaj_metni(args.harness, veri if isinstance(veri, dict) else {})
        skiller, nedenler = eslesen_skiller(mesaj) if len(mesaj.strip()) >= 8 else ([], [])
        if not skiller:
            print("{}")
            return 0
        kaydet(args.harness, skiller)
        print(json.dumps(cikti(args.harness, yonlendirme_metni(args.harness, skiller, nedenler)), ensure_ascii=False))
    except Exception:  # Hook asla ajani durdurmaz.
        print("{}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
