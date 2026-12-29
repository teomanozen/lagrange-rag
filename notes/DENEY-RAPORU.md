# Lagrange Logistics RAG — Deney Raporu

Son güncelleme: 2026-12-29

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
| Retrieval parametreleri | `RETRIEVAL_K = 20`, `FINAL_K = 3` | `implementation/answer.py` |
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
| Cevap modeline giden parça 10 → 3 (Teo, 2026-12-28) | 10 parçayla her soruda 65 belgenin ortalama 7'si geliyor, sade sistem 4.73 alıyordu; eklenen parçaların katkısını görecek yer kalmıyordu. Aynı kayıtlardan hesap: doc recall 10'da %95, 5'te %92, 3'te %86; belgesi eksik soru 8, 12, 19. Bedeli: üç belge isteyen `spanning` soruları çok zorlaşır | Kodda; bütün deneylerde aynı |
| Puanlama yalnız sorulan şeye bakar (2026-12-28) | Beklenen cevaptaki ek notlar, biçim farkı ve belgelerden gelen doğru ayrıntılar puan kırdırıyordu. Sınır: puanlayan belgeleri görmez, uydurulmuş ek ayrıntıyı ancak beklenen cevapla çelişirse yakalar | Kodda; `evaluation/check_judge.py` ile sınandı, 20/20 |

`ingest_id` biçimi: `<strateji><boyut>-<tarih>`, örnek `llm450-2026-12-22`.
Aynı gün ikinci ingest olursa sonuna `-b` eklenir.

---

## 3. Deneyleri Okuma Rehberi

- **R01 → R06:** parçalar tek tek **eklenir**. Bir satırın üsttekinden farkı, eklenen parçanın katkısıdır.
- **L01 → L04:** tam sistemden (R06) tek parça **çıkarılır**. R06'dan farkı, o parçanın hâlâ ne kadar gerekli olduğudur.
- L04 ile R05 aynı ayardır, ikinci kez ölçmek gerekmez.

### Hedef (Teo'nun kararı, 2026-12-29, R05 ölçülmeden önce)

Referans: 10 parçayla (R03-K10) 104 sorunun yalnız 3'ünde gerçek hata vardı. Amaç buna 3 parçayla yaklaşmak.

| Ölçü | R04'teki durum | Hedef |
| --- | :---: | :---: |
| Doğru cevap (accuracy 4 veya 5) | 87/104 | en az 95 |
| `direct_fact` doğru cevap | 48/55 | en az 53 |
| `no_answer` doğru cevap | 8/8 | 8/8 |
| Yanlış kişi söyleyen cevap | 3 (S2, D1, DF-C04b) | 0 |
| Doc recall | %87.8 | en az %95 |

Yanlış kişi satırı en önemlisi: "bilmiyorum" demek zararsız, yanlış isim vermek değil. MRR için hedef yok, sorunun yerini bulmaya yarıyor.

---

## 4. Kategori Bazlı Puanlar (Accuracy 1–5 / Doc Recall %)

| Kategori | Soru Sayısı | R01 (RAG kapalı) | R02 (Basit chunk) | R03 (+LLM chunk) | R04 (+rewrite) | R05 (+rerank) | R06 (+routing) |
| --- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `direct_fact` | 55 | | | 4.49 / 93 | 4.49 / 95 | | |
| `temporal` | 8 | | | 5.00 / 88 | 5.00 / 88 | | |
| `spanning` | 8 | | | 2.50 / 48 | 2.62 / 48 | | |
| `no_answer` | 8 | | | 4.88 / – | 4.88 / – | | |
| `conversational` | 8 | | | 2.50 / 44 | 3.50 / 69 | | |
| `numerical` | 6 | | | 5.00 / 100 | 5.00 / 100 | | |
| `disambiguation` | 6 | | | 4.33 / 100 | 3.67 / 83 | | |
| `context_override` | 5 | | | 5.00 / 100 | 5.00 / 100 | | |

Bütün sütunlar 3 parça ve yeni puanlama kuralıyla doldurulur. İlk R03 ölçümü (10 parça, eski kural) ayrı tutulur ve bu tabloyla karşılaştırılmaz: `direct_fact` 4.98 / 100, `temporal` 4.88 / 94, `spanning` 3.88 / 71, `no_answer` 4.12 / –, `conversational` 4.50 / 81, `numerical` 5.00 / 100, `disambiguation` 4.00 / 100, `context_override` 5.00 / 100.

---

## 5. Ne Şaşırttı, Ne Öğrendik

_Her deneyden sonra bir iki cümle: beklediğim neydi, ne çıktı, neden olabilir?_

**R03-K10 (sade sistem, 10 parça, eski puanlama, 2026-12-28), ajan okuması:**
- 104 sorunun 90'ı doğrulukta 5 aldı, ortalama 4.73. 5'in altında kalan 14 cevap okundu: 3'ü gerçek hata (S2, S7, C2), 11'inde cevap bence doğru ama puanlama sert.
- Üç gerçek hatanın üçü de arama hatası: gereken belge ilk 10'a girmedi (S2 `company/overview.md`, S7 `employees/yusuf-aksoy.md`, C2 `employees/mira-castell.md`). Cevap modeli üçünde de uydurmadı, "bilgi yok" dedi.
- Beklenmeyen: rewrite kapalıyken 8 `conversational` sorunun 7'si 5 aldı.
- Tavan etkisi: sade sistem 5'e çok yakın. Rewrite, rerank ve routing'in genel ortalamaya katabileceği en fazla 0.27 puan; puanlama oynaklığından ayırmak zor. Karşılaştırmada bu üç soruya, MRR'ye ve doc recall'a da bakılacak.
- Puanlama sorunu: beklenen cevaptaki ek notlar ("Mira Castell başka biri" gibi) sorulmadığı halde puan kırdırıyor. Doğruluğu 5 olan 23 cevapta tamlık 5'in altında. Kural değişecekse bütün deneylerde aynı olmalı; cevaplar kayıtlı, yalnız puanlama tekrarlanabilir.

**R03 (sade sistem, 3 parça, yeni puanlama, 2026-12-29), ajan okuması:**
- 104 sorunun 85'i 5, biri 4, 18'i 1 aldı. 18 cevabın hepsi okundu: hepsi gerçekten yanlış veya eksik, puanlama hatası yok.
- 18 hatanın 14'ünde aynı soru 10 parçayla 5 almıştı. Getirilen ilk 3 parçanın belgeleri 104 soruda da aynı; yani bu kayıp aramanın bozulmasından değil, gereken parçanın 4-10. sırada kalmasından. Rerank'in kapatabileceği açık bu.
- Hatalar üç grup: 5 `conversational` (C1, C2, C5, C6, C7; soru geçmiş olmadan aranıyor), 5 `spanning` (S1, S2, S5, S7, S8; ikinci belge gelmiyor), 8 benzer belge (D5 ve 7 `direct_fact`; olay numaraları ve sözleşmeler birbirine karışıyor).
- D5, DF-P20, DF-C02b ve DF-C08a'da doc recall %100 ama cevap yanlış: doğru belge geldi, cevabın olduğu parça gelmedi. Doc recall belgeye bakar, parçayı görmez.
- İki cevap yanlış isim verdi (S2 ve DF-C04b, ikisi de "Grace Obi"). Kalanların çoğu "bilgi yok" dedi.

**R04 için ölçümden önce yazılan tahmin (ajan, 2026-12-29):** Rewrite açık, rerank kapalıyken 3 yer sırayla dağılır: orijinal 1., yeniden yazılan 1., orijinal 2. Yeniden yazılan sorunun 2. parçası dışarıda kalır. Satır 13'te (C2) doğru parça 25 Aralık'ta bu karışık listede 4. sıradaydı; bu yüzden C2 R04'te büyük olasılıkla yine yanlış çıkar. Asıl artış R05'te beklenir.

**R04 (+ rewrite, 3 parça, 2026-12-29), ajan okuması:**
- Doğru cevap (accuracy 4 veya 5) 86'dan 87'ye çıktı. Üç soru düzeldi (C1, C6, DF-I03b), ikisi bozuldu (D1, DF-C02c). Net bir soru; genel ortalamadaki 0.05'lik artış tek başına kanıt sayılmaz.
- Rewrite beklenen yerde yardım etti: `conversational` 8'de 3'ten 5'e çıktı. C2, C5 ve C7 hâlâ yanlış; C2 için yazılan tahmin tuttu.
- `disambiguation` tek soru yüzünden düştü (D1). R03'te doğru belge 3. sıradaydı; yeniden yazılan sorunun getirdiği `company/about.md` araya girince dışarıda kaldı. Bu grupta geçmiş yok, rewrite'ın ekleyeceği bilgi de yok. Model benzer isimli kişinin (Mira Castell) tarihini verdi.
- DF-C02c aynı nedenle bozuldu: orijinal sorunun 3. parçası yerini kaybetti.
- `about.md` C2'de de yeniden yazılan sorudan geldi. Olası neden: rewrite soruya "Lagrange Logistics" ekliyor. Yeniden yazılan sorular kaydedilmediği için doğrulanmadı.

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
- **2026-12-28 — Toplu ölçüm kodu (`evaluation/run.py`):** Ayarı `deney-tablosu.csv` satırından okur, kodla uyuşmazsa durur. Her soruyu hemen kaydeder, yarıda kalırsa sürdürür, 104 soru bitince tabloyu doldurur. `eval.py`'de puanlama ayrı fonksiyona (`judge_answer`) alındı; süre artık yalnız sistemi ölçer. Sahte cevaplarla denendi, gerçek çağrıyla henüz çalıştırılmadı. R01, R02 ve R06 için gereken kod yok.
- **2026-12-28 — R03 tamamlandı (104 soru):** İlk 5 soruyu ajan, kalanını Teo çalıştırdı. MRR 0.790, nDCG 0.806, doc recall %95.5, doğruluk 4.73, tamlık 4.42, ilgililik 4.26. Sistem $0.0432, puanlama $0.0808, ortalama cevap süresi 1.2 sn. Puanlama bir kez yapıldı.
- **2026-12-28 — Ayar değişti:** `FINAL_K` 10 → 3, puanlama kuralı yenilendi. Biten ölçüm tabloda `R03-K10` satırına taşındı, `R03` satırı yeni ayar için boşaltıldı. Yeni kuralı sınamak için `evaluation/check_judge.py` yazıldı (14 kayıtlı + 6 elle yazılmış yanlış cevap); sahte puanlarla denendi, gerçek çağrıyla henüz çalıştırılmadı.
- **2026-12-28 — Yeni puanlama kuralı sınandı (Teo çalıştırdı):** 20 cevabın 20'si beklendiği gibi. Haksız puan kırılan 11 cevap 5'e çıktı, gerçekten yanlış 3 cevap 1'de kaldı, elle yazılan 6 yanlış cevap 1 aldı. Tamlık iki cevapta 4 (NA6, D3). $0.0182. Sınır: kural bu 14 kayıtlı cevaba bakılarak yazıldı ve elle yazılan yanlışlar kolay; kısmen doğru cevaplar denenmedi.
- **2026-12-29 — R03 yeni ayarla tamamlandı (104 soru, Teo çalıştırdı):** 3 parça, yeni puanlama kuralı. MRR 0.766, nDCG 0.791, doc recall %85.8, doğruluk 4.30, tamlık 4.28, ilgililik 4.12. Sistem $0.0185, puanlama $0.0888, ortalama cevap süresi 1.3 sn. Puanlama bir kez yapıldı.
- **2026-12-29 — R04 tamamlandı (104 soru, Teo çalıştırdı):** R03 + rewrite. MRR 0.776, nDCG 0.80, doc recall %87.8, doğruluk 4.35, tamlık 4.31, ilgililik 4.12. Sistem $0.0237, puanlama $0.0885, ortalama cevap süresi 2.3 sn (R03'te 1.3). Puanlama bir kez yapıldı.
- **2026-12-29 — `rerank` numara kontrolü (Teo'nun onayıyla, R05'ten önce):** Modelin tekrarladığı ya da uydurduğu parça numaraları atılıyor, unuttukları sona ekleniyor. Önceden tekrar eden parça iki yer kaplıyor, 0 listenin son parçasını getiriyor, olmayan numara hata veriyordu. 7 sahte cevapla denendi. R03 ve R04'te rerank kapalıydı, sonuçları etkilenmez.
