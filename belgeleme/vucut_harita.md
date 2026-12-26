# vucut_harita.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/vucut_harita.py`
- **Açıklama:** vucut_harita.py — Bilgisayarı organizmanın kendi vücudu gibi haritalar.

Sistem kaynaklarını (CPU, RAM, disk, ağ, USB, süreç, servis, paket)
organizmanın "vücut parçaları" olarak tanımlar. Her parça:
  * isim: vücut parçası adı (ör. "beyin", "kalp", "benek")
  * tur: parça türü (islemci, bellek, depolama, ag, usb, surec, servis, paket)
  * durum: 0..1 sağlık/etkinlik oranı
  * komutlar: bu parçayı kontrol etmek için kullanılabilecek komutlar
  * ogrenildi_mi: organizma bu parçayı öğrenmiş mi

Organizma bu harita üzerinden "kendini" keşfeder ve kontrol eder.

## Sınıflar (Classes)

### VucutHaritasi

**Ne işe yarar:** Bilgisayarı organizmanın vücudu olarak haritalar. Her sistem kaynağı bir "vücut parçası"dır.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

**Açık metodlar:**
- `komut_katalogunu_yukle`
- `komut_ekle_parçaya`
- `komutlari_parçaya_dağıt`
- `parça_öğrenildi`
- `parça_sağlığını_güncelle`
- `öğrenilme_oranı`
- `komut_öğrenilme_oranı`
- `rapor`
- `kaydet`
- `yükle`

**Özel metodlar:**
- `__init__`
- `_harita_olustur`
- `_parça_bul`

## Vücut Parçaları

| Parça | İsim | Tür | Komutlar | Not |
|-------|------|-----|----------|-----|
| beyin | Beyin (İşlemci) | islemci | lscpu, uname, nproc, ps, pgrep, pstree | Organizmanın karar ve işlem merkezi |
| kalp | Kalp (Bellek) | bellek | free, vmstat, cat /proc/meminfo | Organizmanın can akışı ve enerji deposu |
| benek | Benek (Disk Depolama) | depolama | df, du, lsblk, stat, mount | Organizmanın hafıza ve depolama organı |
| solunum | Solunum (Ağ) | ag | ip, ss, netstat, ping, dig, nslookup, host, whois, traceroute, nmap, curl, wget | Organizmanın dış dünya ile iletişim kanalı |
| dokunma | Dokunma (USB / Donanım) | usb | lsusb, lspci, lshw, dmidecode, sensors | Organizmanın fiziksel algı organı |
| sinir | Sinir Sistemi (Süreçler) | surec | ps, pgrep, pstree, top, htop, kill, systemctl, service | Organizmanın sinir ve refleks sistemi |
| hormon | Hormon Sistemi (Servisler) | servis | systemctl, service, systemd | Organizmanın endokrin ve düzenleme sistemi |
| beslenme | Beslenme (Paket Yönetimi) | paket | dpkg, apt-cache, apt, dpkg-query | Organizmanın beslenme ve büyüme organı |

## Komut Dağıtımı

`komutlari_parçaya_dağıt()` metodu komut_katalog.json'daki tüm komutları
komut adına göre uygun vücut parçalarına dağıtır:

- cpu, lscpu, nproc, uname → beyin
- free, vmstat, meminfo → kalp
- df, du, lsblk, stat, mount → benek
- ip, ss, netstat, ping, dig, nslookup, curl, nmap → solunum
- lsusb, lspci, lshw, sensors → dokunma
- ps, pgrep, pstree, kill, systemctl → sinir
- dpkg, apt-cache, apt → beslenme

## Dosya

- `zeka/vucut_harita.json`: Vücut haritasının kalıcı kopya (isteğe bağlı)
