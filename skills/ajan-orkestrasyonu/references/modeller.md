# Model tablosu (tek kaynak)

Plan ya da model değişince yalnız bu dosya güncellenir; diğer skill'ler buraya bağlanır.
Her zaman önce kota aracın (ör. `ai-limitler --sec <tur>`); araç bu tabloyla uyumlu olmalı. Aşağıdaki değerler bir örnek kurulumdur; kendi planına göre düzenle.

## Şu an geçerli
| Sağlayıcı | Çalışan model | Not |
|---|---|---|
| Codex (`codex exec`) | `gpt-6-luna` (effort `low`/`medium`/`high`) | Ücretsiz planda yalnız bu model çalışabilir. `gpt-6.1-sol`, `gpt-6.1-terra`, `gpt-6-astra` "not supported" verir; plan yükselirse tabloyu güncelle. |
| Gemini (`agy --model`) | `gemini-4-hydrogen-high` | Alt ajan varsayılanı: ağır okuma/yazma. |
| Gemini | `gemini-4-hydrogen-medium` | Hafif iş. |
| Gemini | `gemini-4-argon` | Zor karar/hakem; haftalık limitli, idareli kullan. |
| Claude (`Agent` aracı) | `haiku`, `sonnet`, `opus`, `fable` | Claude limiti okunamıyorsa yalnız kısa iş ver. |

## Görev → model
| Görev | Model |
|---|---|
| Basit / okuma | Codex luna low ya da Gemini hydrogen-medium |
| Orta kod / test | Codex luna high ya da Claude sonnet |
| Ağır / mimari | Claude opus ya da Gemini argon |
| Kontrol | Uygulayandan farklı model |

Kural: Codex `gpt-6-luna` (ücretsiz) zayıf modeldir: lider, sunucu işi ya da çok adımlı iş verme; yalnız kabul ölçütü net, tek adımlı lane (okuma, küçük betik, biçim dönüştürme). Lider ya da ağır iş için Gemini hydrogen-high / argon ya da Claude.

Bilinmeyen model adı uydurma; liste: `agy models`, `~/.codex/models_cache.json`.
