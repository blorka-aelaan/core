# test_ag.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/test_ag.py`
- **Açıklama:** AG_TARA (Faz 0+1): kapsam kilidi + nmap/ping/ip kapıları + duraklama.

Kontroller (fixture'lar 2026-10-15 canlı yakalamadan: nmap/ping/ip):
1) BEYAZ'a nmap/ping eklendi
2) Kapsam VARSAYILAN RED: dosya yok / bozuk / acik:false → tarama yok
3) Allowlist teyidi: kapsam içi ✓, dışı ✗, v6 ✗, bozuk ip ✗;
   idari red (dosya değişimi) ANINDA geçerli — restart gerekmez
4) Aday üretimi: 192.168.1.0/24 (254) + 127.0.0.1 (döngü tek aday),
   soğuma aynı ip'yi ikinci seçimde dışlar (least-tried + cooldown)
5) _harita kapıları: nmap/ping/traceroute argv'si hız/süre limitli; 'ip' kapısı
   yalnızca komsu_var (kanıt) varken; kapsam dışı → kapı YOK
6) _dogrula fixture'ları: nmap/ping/ip çıktıları zemin gerçeğiyle
   eşleşince kazanç; uyuşmazlık/kanıt yoksa asla kazanç
7) maske = {cmd:nmap, cmd:ping[, cmd:ip][, cmd:traceroute]}; _hedef_kur AG_TARA üretir
8) duraklama: 3. başarısızlık → duraklama kanıtı + hedef tazelenir;
   başarıda duraklama YOK, ödül ODUL
9) kapsam kilitliyken uygula ["true"] çalıştırır (nmap ASLA çalışmaz)
10) canlı uçtan uca: gerçek nmap/ping/ip → ODUL (ağ yoksa atlanır)
11) BENI_TARA kapsamı: ben_tarama VARSAYILAN RED (ayrı bayrak);
    port aralıkları least-tried + soğuma ile keşfedilir
12) _harita BENI argv'leri (nmap -sV / ss / curl) + maske tek kaynaktan;
    ben_tarama kapalıyken kapı YOK; _hedef_kur BENI üretir
13) _dogrula BENI: nmap/ss/curl iddiaları /proc LISTEN zemin gerçeğiyle
    eşitlenir; kanıt yoksa (/proc okunamaz) asla kazanç
14) canlı uçtan uca: gerçek nmap -sV/ss/curl → ODUL (/proc yoksa atlanır)

## Fonksiyonlar (Functions)

### komut_eylemleri()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)

### yeni_kullan()

**Ne işe yarar:** (açıklama yok)

**Nerede kullanılır:** Bu dosya doğrudan başka bir dosyada import edilmiyor (ana modül veya test dosyası olabilir)
