"""Aelaan Imza — AST tabanlı kod analizi.

Bir Python dosyasındaki her class ve def'in yapısal hash'ini hesaplar.
Yorum ve boşluk değişikliklerinden etkilenmez. Def yeniden adlandırıldığında
eski hash ile yeni hash aynı olduğu için "yeniden_adlandi" olarak tespit edilir.

Kullanım::

    from aelaan.imza import imzalar, karsilastir, etki_imzalari

    kaynak = open('body.py', encoding='utf-8').read()
    imz = imzalar(kaynak)
    print(len(imz))  # class ve def toplamı

    eski = imzalar(open('body_v1.py').read())
    yeni = imzalar(open('body_v2.py').read())
    fark = karsilastir(eski, yeni)
    print(fark['eklendi'], fark['silindi'], fark['degisti'], fark['yeniden_adlandi'])

    etki = etki_imzalari(kaynak)
    print(etki['Body.go'])  # {'okur': [...], 'yazar': [...], 'cagirir': [...]}
"""

import ast
import copy
import hashlib


def _hash(dugum):
    """Bir class/def düğümünün yapısal SHA-256 özetini (ilk 12 hane) döndürür.

    Ad boşaltılarak hash'lenir; bu yüzden yeniden adlandırma hash'i değiştirmez.
    Yorum ve boşluk AST'de yer almadığı için onları da etkilemez. Class için iç
    def/class gövdeleri dışarıda bırakılır; sadece sınıfın kendi gövdesi hash'lenir.
    """
    d = copy.deepcopy(dugum)
    d.name = ''  # ad hash'e girmesin -> yeniden adlandirma yakalanir
    if isinstance(d, ast.ClassDef):  # sinifin kendi hash'i: ic def'ler haric
        d.body = [b for b in d.body
                  if not isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
    return hashlib.sha256(ast.dump(d).encode()).hexdigest()[:12]


def imzalar(kaynak):
    """{'Body.read': 'hash', ...} - yorum ve bosluktan etkilenmez"""
    cikti = {}

    def gez(dugum, onek=''):
        """Düğümün çocuklarını özyinelemeli gezer; iç içe adı 'Sinif.metot' biçiminde kurar."""
        for c in ast.iter_child_nodes(dugum):
            if isinstance(c, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                ad = onek + c.name
                cikti[ad] = _hash(c)
                gez(c, ad + '.')

    gez(ast.parse(kaynak))
    return cikti


def karsilastir(eski, yeni):
    """İki imza sözlüğünü (imzalar() çıktısı) karşılaştırır.

    Döner: {'eklendi', 'silindi', 'degisti', 'yeniden_adlandi'}. Silinen bir adın
    hash'i yeni eklenen bir adla aynıysa ikisi birden eklendi/silindi listesinden
    çıkarılır ve (eski_ad, yeni_ad) çifti olarak 'yeniden_adlandi' altına yazılır.
    """
    eklendi = [a for a in yeni if a not in eski]
    silindi = [a for a in eski if a not in yeni]
    degisti = [a for a in yeni if a in eski and yeni[a] != eski[a]]
    tersi = {eski[a]: a for a in silindi}
    yeniden = [(tersi[yeni[a]], a) for a in eklendi if yeni[a] in tersi]
    r_eski = {o for o, _ in yeniden}
    r_yeni = {n for _, n in yeniden}
    return dict(
        eklendi=[a for a in eklendi if a not in r_yeni],
        silindi=[a for a in silindi if a not in r_eski],
        degisti=degisti,
        yeniden_adlandi=yeniden,
    )


def etki_imzasi(dugum):
    """Bir def'in statik etki imzasi: neyi okur, neyi yazar, kimi cagirir."""
    okur, yazar, cagirir = set(), set(), set()
    for n in ast.walk(dugum):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == 'self':
            (yazar if isinstance(n.ctx, (ast.Store, ast.Del)) else okur).add(n.attr)
        elif isinstance(n, ast.Call):
            f = n.func
            if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == 'self':
                cagirir.add(f.attr)
            elif isinstance(f, ast.Name):
                cagirir.add(f.id)
    okur -= cagirir  # self.metot() cagrisi veri okuma sayilmasin
    return {'okur': sorted(okur), 'yazar': sorted(yazar), 'cagirir': sorted(cagirir)}


def etki_imzalari(kaynak):
    """Her class/def için etki imzasi dondurur."""
    cikti = {}

    def gez(d, onek=''):
        """Düğümün çocuklarını özyinelemeli gezer; her def için etki imzasını hesaplar (class'lar atlanır, içleri gezilir)."""
        for c in ast.iter_child_nodes(d):
            if isinstance(c, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                ad = onek + c.name
                if not isinstance(c, ast.ClassDef):
                    cikti[ad] = etki_imzasi(c)
                gez(c, ad + '.')

    gez(ast.parse(kaynak))
    return cikti