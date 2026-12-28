# Lagrange Logistics RAG — Deney Raporu

Son güncelleme: 2026-12-28

Bu dosya **nedenleri ve öğrenilenleri** tutar. Her deneyin ayarları ve genel puanları yalnız
`notes/deney-tablosu.csv` içindedir (Excel / Numbers ile açılır); buraya kopyalanmaz.
Ham JSON çıktıları: `evaluation/results/<config>_<YYYY-MM-DD>.json`

---

## 1. Aktif Konfigürasyon (Şu An Kodda Olanlar)

| Görev | Model / Değer | Dosya |
| --- | --- | --- |
| LLM Chunking | `openai/gpt-5.4-nano` (`AVERAGE_CHUNK_SIZE = 450`) | `implementation/ingest.py` |
| Embedding | `text-embedding-3-large` | `implementation/ingest.py`, `implementation/answer.py` |
| Cevap / Rewrite / Rerank | `openai/gpt-5.4-nano` | `implementation/answer.py` |
| LLM-as-a-Judge | `gpt-5.4-mini` | `evaluation/eval.py` |
| Retrieval parametreleri | `RETRIEVAL_K = 20`, `FINAL_K = 10` | `implementation/answer.py` |
| Varsayılan anahtarlar | `USE_REWRITE = 1`, `USE_RERANK = 1` | `implementation/answer.py` |
| Bilgi tabanı | 65 doküman (dondurulmuş, ortalama ~812 karakter / 128 kelime) | `knowledge-base/` |
| Test seti | 104 soru (55 `direct_fact` + 49 tuzak; retrieval metrikleri 96 soruda, 8 `no_answer` hariç) | `evaluation/tests.jsonl` |

---

## 2. Kararlar ve Nedenleri

| Karar | Neden | Durum |
| --- | --- | --- |
| Parça hedefi 100 → 450 karakter | 100'de parça sayısı gereksiz artar ve bağlam kopar; belgenin tamamı tek vektör olunca da anlamlar karışır | Ölçülmedi |
| Her parçaya `date` etiketi | Belge bölününce tarih kaybolabiliyor (tek belgelik denemede iki parçada da yoktu) | Kodda ve veritabanında (153/153 parça); cevap modeli henüz görmüyor |
| Puanlayan model, cevap verenden farklı | Aynı olursa model kendi cevabını puanlar | Kodda |
| Karşılaştırılan deneylerde aynı `ingest_id` | LLM parçalaması her ingest'te değişebilir; puan farkının nedeni karışmasın. İstisna: R02 ve L01, çünkü orada ölçülen şey parçalamanın kendisi | Kural |

`ingest_id` biçimi: `<strateji><boyut>-<tarih>`, örnek `llm450-2026-12-22`.
Aynı gün ikinci ingest olursa sonuna `-b` eklenir.

---

## 3. Deneyleri Okuma Rehberi

- **R01 → R06:** parçalar tek tek **eklenir**. Bir satırın üsttekinden farkı, eklenen parçanın katkısıdır.
- **L01 → L04:** tam sistemden (R06) tek parça **çıkarılır**. R06'dan farkı, o parçanın hâlâ ne kadar gerekli olduğudur.
- L04 ile R05 aynı ayardır, ikinci kez ölçmek gerekmez.

---

## 4. Kategori Bazlı Puanlar (Accuracy 1–5 / Doc Recall %)

| Kategori | Soru Sayısı | R01 (RAG kapalı) | R02 (Basit chunk) | R03 (+LLM chunk) | R04 (+rewrite) | R05 (+rerank) | R06 (+routing) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `direct_fact` | 55 | | | | | | |
| `temporal` | 8 | | | | | | |
| `spanning` | 8 | | | | | | |
| `no_answer` | 8 | | | | | | |
| `conversational` | 8 | | | | | | |
| `numerical` | 6 | | | | | | |
| `disambiguation` | 6 | | | | | | |
| `context_override` | 5 | | | | | | |

---

## 5. Ne Şaşırttı, Ne Öğrendik

_Her deneyden sonra bir iki cümle: beklediğim neydi, ne çıktı, neden olabilir?_

---

## 6. Tekil Test & Ingest Günlüğü

- **2026-12-22 — Ingest öncesi ayar:** `AVERAGE_CHUNK_SIZE = 450`, prompt `"around {how_many} chunks"`, judge `gpt-5.4-mini`. İlk ingest bekleniyor (`preprocessed_db/` henüz oluşturulmadı).
- **2026-12-22 — Tek belge denemesi:** `orbit-express.md`, 1 çağrı, yaklaşık 0,0006 $. 2 parça çıktı; tablo bütün kaldı, metin birebir korundu, parçalar arasında örtüşme yoktu (prompt ~%25 istiyor). Veritabanına yazılmadı.
- **2026-12-22 — İlk ingest (`llm450-2026-12-22`):** 65 belge, 152 parça, 1 dk 17 sn. Örtüşme talimatı %15-20. 41 belge 2, 18 belge 3 parça oldu. Parçalarda `date` etiketi yok. Kod: commit `3787a6c`. Lunar Line 2067 broşüründe fiyat parçasının metninde yıl geçmiyor.
- **2026-12-22 — Maliyet sayacı:** `implementation/usage.py` her adımın token ve tahmini maliyetini yazar. Tabloda `system_cost_usd` = embedding + rewrite + rerank + cevap, `judge_cost_usd` = yalnız puanlama. Sahte cevaplarla test edildi, gerçek çağrıyla henüz denenmedi.
- **2026-12-22 — İkinci ingest (`llm450-2026-12-22-b`):** 153 parça, 1 dk 18 sn, 65 parçalama çağrısı + 1 embedding, liste fiyatıyla $0.041. Her parçada `date` var. İlk ingest'in yerine geçti; ölçümler bununla yapılacak.
- **2026-12-22 — Cevap modeli değişti:** Rewrite, rerank ve cevap `groq/openai/gpt-oss-120b` yerine `openai/gpt-5.4-nano`. Neden: Teo'nun Groq üyeliği yok, OpenAI'ın veri paylaşımlı günlük ücretsiz kotası nano'yu kapsıyor. Sınır: cevap veren ve puanlayan (`gpt-5.4-mini`) aynı firmadan; puanlar biraz cömert olabilir.
- **2026-12-22 — Tekrar deneme sınırı:** API hatasında en fazla 5 deneme, her hata ekrana yazılır (`implementation/retrying.py`). Önceden sonsuz ve sessizdi.
- **2026-12-25 — İlk gerçek soru (satır 0, T1, `temporal`):** Teo çalıştırdı; rewrite ve rerank kapalı, `llm450-2026-12-22-b`. "What is the current Lunar Line price per kg?" → 3,650 cr/kg, doğru. MRR 1.0, nDCG 0.94, doc recall %100; accuracy 5, completeness 4 (eski fiyatı söylemediği için), relevance 5. Toplam $0.00124 (cevap 0.00047, puanlama 0.00076). Maliyet sayacı gerçek çağrıyla ilk kez çalıştı. Tek soru, ölçüm sayılmaz.
- **2026-12-25 — İkinci gerçek soru (satır 13, C2, `conversational`):** Teo çalıştırdı; rewrite ve rerank kapalı. "When did she join?" → cevap yok, "elimdeki bilgide yok" dedi. Doc recall %0, MRR 0.06; accuracy 1, completeness 1, relevance 3. $0.00124. Hata aramada: soru geçmiş olmadan vektöre çevrildiği için "she" kayboluyor.
- **2026-12-25 — Kodda bulunan sorun (ilki aynı gün düzeltildi, bkz. alt satır; rerank kısmı açık):** `answer.py` rewrite sonuçlarını orijinal sorunun 20 parçasının arkasına ekliyor, rerank kapalıyken ilk 10 alınıyor. Yani rewrite tek başına hiçbir şeyi değiştirmiyor; R04 = R03, L03'te de rewrite etkisiz. Ayrıca rerank, yeniden yazılmış soruyu değil orijinal soruyu görüyor.
- **2026-12-25 — `merge_chunks` düzeltildi (Teo'nun onayıyla, commit `958c518`):** Orijinal ve yeniden yazılmış sorunun parçaları artık sırayla karıştırılıyor, tekrarlar atlanıyor. Rewrite kapalıyken sonuç aynı. Sahte verilerle test edildi, gerçek çağrıyla henüz denenmedi.
- **2026-12-25 — Satır 13 tekrar, yalnız rewrite açık (`merge_chunks` düzeltmesiyle):** "Mira Castell joined in 2060-04", doğru. Doc recall %0 → %100, MRR 0.06 → 0.25, accuracy 1 → 4, completeness 1 → 4, relevance 3 → 5. $0.00123, 4 LLM çağrısı. Judge bir puanı yalnız tarih biçimi için kırdı ("2060-04" yerine "April 2060"). Benzer isim (Mira Castellanos) karışmadı. Tek soru, ölçüm sayılmaz.
- **2026-12-25 — Satır 13, aynı ayar, ikinci kez (Teo çalıştırdı):** Arama puanları birebir aynı (MRR 0.25, nDCG 0.46, doc recall %100). Cevap yine 2060-04, ama judge bu kez 5/5/5 verdi (önceki 4/4/5). Judge oynaklığının ilk örneği. $0.00115.
- **2026-12-25 — Tek soru çıktısı genişletildi (commit `91a0d42`):** Yeniden yazılan soru ve gelen 10 parçanın sırası ekrana yazılıyor. Arama puanı artık cevap modelinin gördüğü aynı parçalardan hesaplanıyor (tek soruda rewrite 2 yerine 1 kez çalışır). Sahte verilerle test edildi.
- **2026-12-25 — Satır 13'ün puanları nereden geliyor (puanlardan geriye hesaplandı):** Doğru parça 4. sırada, iki kelimeyi de içeriyor → MRR 1/4. Kelimelerden biri ayrıca 6., öbürü 10. sırada → nDCG 0.48 ve 0.44, ortalama 0.46.
- **2026-12-25 — Satır 13, ayrıntılı çıktıyla (Teo çalıştırdı):** Yeniden yazılan soru: "When did Mira Castell join Lagrange Logistics?". Doğru parça 4. sırada; "Mira Castell" 6. sırada Castellanos'un belgesinde, "2060" 10. sırada `history.md` içinde de sayılıyor, yani anahtar kelime puanları yanlış belgeyi isabet sayabiliyor. 5/5/5, 3 LLM çağrısı, $0.00111.
- **2026-12-28 — Satır 13, rewrite ve rerank açık, kod değişmeden (Teo çalıştırdı):** Rerank doğru parçayı 4. sıradan ilk 10'un dışına attı. Beklenen neden: rerank orijinal soruyu ("When did she join?") görüyor; yeni soruyla tekrar çalıştırılınca sınanacak. İlk 10'un tamamı başka çalışanlar. Doc recall %100 → %0, MRR 0.25 → 0.05, nDCG 0.46 → 0.14, 5/5/5 → 1/1/3. MRR'nin sıfır olmaması yanıltıcı: "Mira Castell" kelimesi 10. sıradaki Castellanos belgesinde eşleşti. Cevap modeli Castellanos'un tarihini vermedi, "bilgi yok" dedi. $0.00225 (rerank 0.00102), 4 LLM çağrısı. Tek soru, ölçüm sayılmaz.
- **2026-12-28 — `fetch_context` düzeltildi (Teo'nun onayıyla):** Rerank artık orijinal soruyu değil, varsa yeniden yazılmış soruyu görüyor. Rewrite kapalıyken davranış aynı. Dört açık/kapalı kombinasyonu sahte verilerle denendi.
- **2026-12-28 — Satır 13, aynı ayar, düzeltmeden sonra (Teo çalıştırdı):** Doğru parça 1. sırada. Doc recall %0 → %100, MRR 0.05 → 1.0, nDCG 0.14 → 1.0, 1/1/3 → 5/5/5. $0.00217 (rerank 0.00101), 4 LLM çağrısı. İki çalıştırma arasında değişen tek şey rerank'e giden soruydu; beklenen neden doğrulandı. Not: rerank kapalıyken de cevap doğruydu (4. sıra, 5/5/5, $0.00111). Bu soruda rerank sırayı iyileştirdi, cevabı değiştirmedi, maliyeti iki katına çıkardı. Tek soru, ölçüm sayılmaz.
