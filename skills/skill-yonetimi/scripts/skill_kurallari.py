"""Kullanici mesajindaki anahtar kelimeleri skill'lere esleyen tablo.

Kaynak: skill-yonetimi/SKILL.md "Is -> zorunlu skill" tablosu. Tabloyu degistirirsen burayi da guncelle.
Her kural: (ad, desen, skill listesi, kisa neden). Desen kucuk harfe cevrilmis metinde aranir.
"""

import re

# Turkce ekleri yakalamak icin kelime koklerine genis desenler kullanildi.
KURALLAR = [
    ("hata", r"\b(hata|bug\b|çalışmıyor|calismiyor|bozul|patlıyor|patliyor|crash|çök|cok(t|uyor)|error|exception|başarısız|basarisiz|açılmıyor|acilmiyor|neden ol(mu|mi)yor|sorun var)",
     ["systematic-debugging"], "kök nedeni bulmadan düzeltme yok"),
    ("kod", r"\b(kod(u|unu|a)? yaz|fonksiyon|özellik ekle|ozellik ekle|implement|refactor|uygulamaya ekle|test yaz|tdd|unit test)",
     ["test-driven-development"], "önce başarısız test"),
    ("fikir", r"\b(yeni özellik|yeni ozellik|fikir|tasarla|nasıl yapal|nasil yapal|öneri|oneri|brainstorm|ne yapabiliriz|mimari)",
     ["brainstorming"], "seçenekleri netleştir, sonra plan"),
    ("plan", r"\b(plan(la|ı|i)?\b|yol haritası|yol haritasi|adım adım|adim adim)",
     ["writing-plans"], "uygulamadan önce yazılı plan"),
    ("plan-uygula", r"\b(planı uygula|plani uygula|plana göre|plana gore|execute plan)",
     ["subagent-driven-development", "executing-plans"], "planı adım adım uygula"),
    ("paralel", r"\b(paralel|aynı anda|ayni anda|bağımsız iş|bagimsiz is)",
     ["dispatching-parallel-agents"], "bağımsız parçaları ayır"),
    ("arayuz", r"\b(arayüz|arayuz|\bui\b|ux|ekran|tasarım|tasarim|css|frontend|web ?sitesi|landing|poster|afiş|afis|logo|tema)",
     ["ozgun-is", "frontend-design"], "şablon görünümden kaçın"),
    ("sunum", r"\b(sunum|slayt|slide|deck|presentation)",
     ["ozgun-is", "frontend-slides"], "özgün sunum"),
    ("yaratici", r"\b(yaratıcı|yaratici|özgün|ozgun|serbest takıl|serbest takil|güzel yap|guzel yap)",
     ["ozgun-is"], "AI slop denetimi"),
    ("guvenlik-tam", r"\b(güvenlik denetimi|guvenlik denetimi|security audit|pentest|pen test|sızma testi|sizma testi|zafiyet|vulnerab|güvenlik açığı|guvenlik acigi)",
     ["security-audit"], "bulgular bağımsız doğrulanır"),
    ("guvenlik-diff", r"\b(pr\b|pull request|commit|diff|değişikliği incele|degisikligi incele).*(güvenlik|guvenlik|security)|(güvenlik|guvenlik|security).*(pr\b|diff|commit|değişiklik|degisiklik)",
     ["differential-review"], "değişiklik odaklı güvenlik incelemesi"),
    ("tarama", r"\b(semgrep|statik analiz|static analysis|kodu tara|güvenlik taraması|guvenlik taramasi)",
     ["static-analysis-semgrep"], "kural tabanlı tarama"),
    ("bagimlilik", r"\b(bağımlılık|bagimlilik|dependenc|supply.?chain|paket riski|lockfile)",
     ["supply-chain-risk-auditor"], "bağımlılık riski"),
    ("apk", r"\b(apk|firebase).*(güvenlik|guvenlik|tara|scan|sızıntı|sizinti|secret|anahtar)|(güvenlik|guvenlik|tara|scan).*\b(apk|firebase)",
     ["firebase-apk-scanner"], "APK güvenlik taraması"),
    ("inceleme", r"\b(code review|kod inceleme|kodu incele|gözden geçir|gozden gecir|review)",
     ["requesting-code-review"], "bağımsız inceleme"),
    ("web-test", r"\b(playwright|tarayıcıda test|tarayicida test|web uygulamasını test|e2e|uçtan uca test|uctan uca test)",
     ["webapp-testing"], "tarayıcıda gerçek test"),
    ("android-test", r"\b(android|kotlin|compose)\b.*\b(test|testler)|\b(test|testler)\b.*\b(android|kotlin)",
     ["testing-setup"], "Android test altyapısı"),
    ("android-perf", r"\b(anr|donuyor|donma|takılıyor|takiliyor|kasıyor|kasiyor|yavaş açıl|yavas acil|r8|proguard|recomposition)",
     ["anr-audit-and-fix", "r8-analyzer", "jetpack-compose-performance"], "Android performans"),
    ("android-guvenlik", r"\b(android|apk)\b.*\b(izin|permission|intent|güvenlik|guvenlik)",
     ["android-permissions-security", "android-intent-security"], "Android güvenliği"),
    ("android-gecis", r"\b(agp ?9|agp9|android gradle plugin|java.?(dan|den|to) ?kotlin|edge.?to.?edge)",
     ["agp-9-upgrade", "kotlin-tooling-agp9-migration", "kotlin-tooling-java-to-kotlin"], "resmi geçiş rehberi"),
    ("rust", r"\b(rust|tauri|cargo)\b.*\b(incele|review|güvenlik|guvenlik|denetle)|\b(incele|review)\b.*\b(rust|tauri)",
     ["rust-review"], "Rust inceleme"),
    ("mcp", r"\b(mcp (sunucu|server)|mcp yaz|mcp server)",
     ["mcp-builder"], "MCP sunucusu yazma"),
    ("insansi-metin", r"\b(yapay zeka kok|yapay zekâ kok|ai gibi|ai kok|insan gibi yaz|doğal yaz|dogal yaz|humaniz|sadeleştir|sadelestir)",
     ["ste80-humanizer"], "AI izlerini temizle"),
    ("diyagram", r"\b(mimari diyagram|mimari çiz|mimari ciz|architecture diagram|stack diyagram|sunucu diyagram|altyapı şema|altyapi sema)",
     ["stack-diagram"], "logolu mimari diyagram"),
    ("python", r"\b(python|\.py\b|pip\b|uv\b|pyproject)",
     ["modern-python"], "uv/ruff ile modern kurulum"),
    ("ekip", r"\b(codex|gemini|agy|claude)\S*\s+(sor|yaptır|yaptir|ver|gönder|gonder|çağır|cagir|danış|danis)|\b(alt ajan|ajanlarla|ekip kur|orkestr|lider mod|ikinci görüş|ikinci gorus)",
     ["ai-ekibi", "ajan-orkestrasyonu"], "doğru modele dağıt"),
    ("akademik", r"\b(makale|bildiri|paper|manuscript|literatür|literatur)",
     ["scientific-writing"], "kaynak izlenebilirliği"),
    ("skill", r"\b(skill (kur|bul|ekle|güncelle|guncelle)|yeni skill)",
     ["skill-yonetimi"], "kaynak ve lisans kontrolü"),
]

# Mesaj bir degisiklik istiyorsa bitirmeden once dogrulama zorunlu.
EYLEM = re.compile(r"\b(düzelt|duzelt|kur\b|kurar|yap\b|yapar|ekle|değiştir|degistir|yaz\b|yazar|fix|güncelle|guncelle|kaldır|kaldir|optimize)")
DOGRULAMA = "verification-before-completion"

DERLENMIS = [(ad, re.compile(desen), skiller, neden) for ad, desen, skiller, neden in KURALLAR]
