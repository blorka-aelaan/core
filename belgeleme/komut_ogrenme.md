# komut_ogrenme.py

## Genel Bilgi

- **Yol:** `/home/emrah/Genel/core/komut_ogrenme.py`
- **Açıklama:** komut_ogrenme.py — Organizmanın sistemdeki TÜM komutları öğrenme organı.

Komut kataloğundaki (komut_katalog.json) her komutu sırasıyla öğrenir:
  1. Komutun `--help` çıktısını okur (body.help())
  2. Komutun ne işe yaradığını anlar (description alanı)
  3. Hangi vücut parçasına bağlandığını kaydeder (vucut_harita.py)
  4. Başarılı/başarısız deneyimlerini kaydeder

Öğrenme salt-okunurdır: komutlar çalıştırılmaz, yalnızca `--help`
ve açıklama okunur. Bu sayede organizma sistemdeki TÜM komutları
"bilir" ama çalıştırmadan önce güvenlik beyni onay vermesi gerekir.

Öğrenme tamamlandığında organizma:
  * Hangi komutu ne işe yarar için bilir
  * Hangi vücut parçasını kontrol eder
  * Hangi komutları güvenli çalıştırabilir

## Öğrenme Önceliği Grupları

Komutlar şu gruplarla sırasıyla öğrenilir:

| Grup | Komutlar |
|------|----------|
| temel | ls, cat, grep, find, ps, df, free, uname, which, file, stat, du, pwd, whoami, date, wc, head, tail, readlink, realpath |
| arac | which, file, stat, du, readlink, realpath, tree, findmnt, mount, lsblk, xargs |
| ag | ip, ss, netstat, ping, dig, nslookup, host, whois, traceroute, curl, wget, nmap, ifconfig, arp, arp-scan, route, ethtool, lsof, netstat, nstat, lnstat, resolveip |
| sistem | systemctl, service, systemd, dpkg, apt-cache, apt, dpkg-query, lscpu, lspci, lsusb, lshw, dmidecode, sensors, lsblk, md5sum, sha256sum, hexdump, xxd, zcat, nstat, lnstat, pstree, lsof, resolveip |
| diğer | Kalan tüm komutlar (alfabetik) |

## Sınıflar (Classes)

### KomutOgrenme

**Ne işe yarar:** Sistemdeki tüm komutları sırasıyla öğrenen organ.

**Nerede kullanılır:** Bu dosya şu dosyalarda import edilerek kullanılır: main, organism

**Açık metodlar:**
- `kataloğu_yükle`
- `bir_komutu_öğren`
- `ilerleme`
- `öğrenilen_komut_listesi`
- `komutu_bul`
- `kaydet`
- `yükle`

**Özel metodlar:**
- `__init__`
- `_güvenlik_kontrol`

## Öğrenme Akışı

Her komut için şu adımlar izlenir:

1. Komut kataloğundan komut bilgisi (description, packages) alınır
2. Vücut parçası bağlantısı kurulur (`vucut_harita._parça_bul()`)
3. `--help` çıktısı okunur (`body.help()`)
4. Güvenlik kontrolü yapılır (`_güvenlik_kontrol()`)
5. Öğrenme kaydı oluşturulur ve journal'e yazılır
6. Vücut haritası güncellenir (`parça_öğrenildi`)

## Güvenlik Kontrolü

Salt-okunur komutlar her zaman güvenlidir:
ls, cat, grep, find, ps, df, free, uname, which, file, stat, du, pwd, whoami, date, wc, head, tail, readlink, realpath, free, lscpu, uname, nproc, lsusb, lspci, lsblk, dpkg, apt-cache, ip, ss, ping, dig, nslookup, host, whois, systemctl, service, stat, mount, lsblk, md5sum, sha256sum, hexdump, xxd, zcat, tree, findmnt, readlink, realpath, lshw, dmidecode, sensors, pstree, lsof, resolveip, nstat, lnstat, netstat, ifconfig, arp, arp-scan, traceroute, dig, nslookup, host, whois, curl, wget, nmap

Yazma yetkisi gerektiren komutlar tehlikeli olarak işaretlenir:
rm, mv, cp, chmod, chown, mkdir, rmdir, dd, mkfs, fdisk, parted, apt-get, apt, yum, dnf, pacman, systemctl, service, systemd, iptables, ufw, firewall, useradd, usermod, userdel, groupadd, passwd, chpasswd, su, sudo

## Dosya

- `zeka/komut_ogrenme.json`: Komut öğrenme durumunun kalıcı kopya
