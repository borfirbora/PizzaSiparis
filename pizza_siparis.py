#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Erişilebilir Pizza Sipariş Formu — İşletim Sistemi Bileşenleri Eğitim Uygulaması
================================================================================
Kör ve az gören kullanıcıların (NVDA, JAWS, Windows Ekran Okuyucusu / Narrator)
standart yerel (native) işletim sistemi arayüz bileşenlerini gerçekçi bir pizza
sipariş senaryosu içinde tanıyıp pratik etmesi için hazırlanmış wxPython
uygulamasıdır.

Çalıştırma:
    python pizza_siparis.py

Öne çıkan özellikler:
- %100 yerel (native) Windows / işletim sistemi kontrolleri
- 5 sekmeli Notebook + MenuBar (Normal/Check/Radio/Alt Menü) + ToolBar + StatusBar
- Bağlam menüsü (Shift+F10 / Uygulama Tuşu / Sağ Tık)
- Tüm standart sistem diyalogları (Message, File, TextEntry, SingleChoice,
  MultiChoice, Colour, Font, Progress)
- Kapatılıp açılabilen Eğitim Modu (Durum Çubuğu ipuçları + F1 Bileşen Rehberi +
  F2 Klavye Kısayolları)
- Sıfır ek bağımlılıklı Windows UIA (UiaRaiseNotificationEvent) canlı anonsları
"""

from __future__ import annotations

import ctypes
import dataclasses
import datetime
import json
import re
import sys
from pathlib import Path
from typing import Callable, Optional

import wx
import wx.adv


# =============================================================================
# 1. SABİTLER, KATALOG VERİLERİ VE FİYATLANDIRMA MODELİ
# =============================================================================

APP_TITLE = "Erişilebilir Pizza Sipariş Formu — OS Bileşenleri Eğitimi"
APP_VERSION = "1.0.0"

PIZZA_SIZES: list[tuple[str, float]] = [
    ("Küçük (24 cm)", 140.0),
    ("Orta (30 cm)", 190.0),
    ("Büyük (36 cm)", 245.0),
    ("Aile Boy (42 cm)", 310.0),
]

DOUGH_TYPES: list[tuple[str, float]] = [
    ("İnce Hamur", 0.0),
    ("Klasik Hamur", 0.0),
    ("Kalın Hamur", 15.0),
    ("Glutensiz Hamur", 35.0),
]

SAUCE_TYPES: list[tuple[str, float]] = [
    ("Özel Domates Sosu", 0.0),
    ("Barbekü (BBQ) Sos", 12.0),
    ("Sarımsaklı Beyaz Krema", 15.0),
    ("Fesleğenli Pesto Sos", 20.0),
]

TOPPINGS: list[tuple[str, float]] = [
    ("Sucuk", 25.0),
    ("Mantar", 18.0),
    ("Siyah Zeytin", 14.0),
    ("Mısır", 12.0),
    ("Yeşil Biber", 12.0),
    ("Kırmızı Soğan", 10.0),
    ("Ekstra Mozzarella", 28.0),
    ("Jalapeno Biberi", 16.0),
    ("Ton Balığı", 35.0),
    ("Füme Kaburga", 42.0),
]

SERVICE_PACKETS: list[str] = [
    "Ketçap Paketi",
    "Mayonez Paketi",
    "Acı Sos Paketi",
    "Peçete ve Islak Mendil",
]

DISTRICTS: list[str] = [
    "Kadıköy / Moda",
    "Beşiktaş / Levent",
    "Çankaya / Kızılay",
    "Karşıyaka / Bostanlı",
    "Nilüfer / Görükle",
    "Muratpaşa / Lara",
]

BRANCHES: list[str] = [
    "Merkez Şube (Tahmini 25 dk)",
    "Sahil Şubesi (Tahmini 30 dk)",
    "Üniversite Şubesi (Tahmini 20 dk)",
    "Kuzey Ekspres Şubesi (Tahmini 35 dk)",
]

ALLERGEN_FILTERS: list[str] = [
    "Gluten",
    "Süt ve Süt Ürünleri (Laktoz)",
    "Sarımsak",
    "Acı Biber / Baharat",
    "Balık / Deniz Ürünleri",
    "Sert Kabuklu Yemişler (Pesto)",
]

PAYMENT_METHODS: list[str] = [
    "Kapıda Nakit",
    "Kapıda Kredi / Banka Kartı",
    "Online Kart ile Ödeme",
    "Yemek Kartı (Multinet / Sodexo)",
]

CATALOG_TREE: dict[str, list[tuple[str, float, str]]] = {
    "Klasik Pizzalar": [
        ("Margarita", 175.0, "Domates sosu, mozzarella peyniri, taze fesleğen."),
        ("Karışık Klasik", 215.0, "Sucuk, sosis, mantar, mısır, zeytin, yeşil biber."),
        ("Sucuksever", 225.0, "Bol dana sucuk, özel domates sosu, mozzarella."),
    ],
    "Gurme Pizzalar": [
        ("Dört Peynirli", 240.0, "Mozzarella, cheddar, parmesan ve rokfor peyniri."),
        ("Füme Kaburga & Roka", 285.0, "Füme dana kaburga, karamelize soğan, taze roka."),
        ("Vejetaryen Bahçe", 205.0, "Izgara kabak, patlıcan, mantar, zeytin, kapya biber."),
    ],
    "Tatlılar": [
        ("Sıcak Çikolatalı Sufle", 95.0, "Akışkan bitter çikolatalı taze fırın sufle."),
        ("Tiramisu", 105.0, "Mascarpone kremalı klasik İtalyan tatlısı."),
    ],
    "Özel Soslar": [
        ("Sarımsaklı Ranch Sos", 20.0, "Fırın kenarları için soğuk sarımsaklı sos."),
        ("Acı Sriracha Dip Sos", 22.0, "Acı severler için yoğun aromalı sos."),
    ],
}

SIDE_ITEMS: list[tuple[str, float]] = [
    ("Kola (1 Litre)", 55.0),
    ("Ayran (300 ml)", 28.0),
    ("Soğuk Çay Şeftali (330 ml)", 35.0),
    ("Maden Suyu (200 ml)", 20.0),
    ("Sarımsaklı Ekmek (4 Dilim)", 65.0),
    ("Fırın Patates Elma Dilim", 75.0),
    ("Soğan Halkası (8 Adet)", 70.0),
]

COUPONS: dict[str, tuple[str, float, str]] = {
    "PIZZA10": ("percent", 10.0, "%10 indirim uygulandı."),
    "ERISIM20": ("percent", 20.0, "Erişilebilirlik özel %20 indirimi uygulandı."),
    "HOSGELDIN": ("fixed", 50.0, "50,00 TL hoş geldin indirimi uygulandı."),
}

SPICE_LABELS = {
    0: "Acısız",
    1: "Çok Hafif Acı",
    2: "Hafif Acı",
    3: "Az Acı",
    4: "Orta-Az Acı",
    5: "Orta Acı",
    6: "Belirgin Acı",
    7: "Acı",
    8: "Çok Acı",
    9: "Aşırı Acı",
    10: "Ekstra Yanıcı Acı",
}

BAKE_LABELS = {
    1: "Hafif Pişmiş",
    2: "Az Kızarmış",
    3: "Standart Pişmiş",
    4: "İyi Kızarmış",
    5: "Çıtır Fırın",
}

EXTRA_CHEESE_PRICE = 28.0
STUFFED_CRUST_PRICE = 35.0
EXPRESS_BAKE_PRICE = 25.0


@dataclasses.dataclass
class OrderItem:
    """Sepetteki tek bir ürün satırını temsil eder."""

    name: str
    details: str
    quantity: int
    unit_price: float

    @property
    def subtotal(self) -> float:
        return round(self.quantity * self.unit_price, 2)

    def to_dict(self) -> dict:
        return dataclasses.asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "OrderItem":
        return cls(
            name=str(data.get("name", "Ürün")),
            details=str(data.get("details", "")),
            quantity=max(1, int(data.get("quantity", 1))),
            unit_price=max(0.0, float(data.get("unit_price", 0.0))),
        )


def calculate_custom_pizza_price(
    size_index: int,
    dough_index: int,
    sauce_index: int,
    topping_indices: list[int],
    extra_cheese: bool = False,
    stuffed_crust: bool = False,
    express_bake: bool = False,
) -> float:
    """Özelleştirilen tek bir pizzanın birim fiyatını hesaplar."""
    price = PIZZA_SIZES[size_index][1]
    price += DOUGH_TYPES[dough_index][1]
    price += SAUCE_TYPES[sauce_index][1]
    for idx in topping_indices:
        if 0 <= idx < len(TOPPINGS):
            price += TOPPINGS[idx][1]
    if extra_cheese:
        price += EXTRA_CHEESE_PRICE
    if stuffed_crust:
        price += STUFFED_CRUST_PRICE
    if express_bake:
        price += EXPRESS_BAKE_PRICE
    return round(price, 2)


def format_tl(amount: float) -> str:
    """Tutarı Türkçe para biçiminde (ör. 245,00 TL) döndürür."""
    formatted = f"{amount:,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{formatted} TL"


@dataclasses.dataclass
class OrderState:
    """Siparişin tüm verilerini, fiyat hesabını, doğrulamasını ve kaydını tutar."""

    # Müşteri & Adres
    full_name: str = ""
    phone: str = ""
    email: str = ""
    door_pin: str = ""
    district: str = DISTRICTS[0]
    address: str = ""
    wants_invoice: bool = False
    tax_no: str = ""
    gift_note: str = ""
    gift_color_hex: str = "#D9381E"
    gift_color_name: str = "Kırmızı (#D9381E)"
    gift_font_desc: str = "Segoe UI, 10 pt"

    # Teslimat & Zamanlama
    delivery_date: str = dataclasses.field(
        default_factory=lambda: datetime.date.today().isoformat()
    )
    delivery_time: str = "19:30"
    contactless: bool = True
    tip_amount: float = 0.0
    branch: str = BRANCHES[0]
    excluded_allergens: list[str] = dataclasses.field(default_factory=list)

    # Sepet & Ödeme
    items: list[OrderItem] = dataclasses.field(default_factory=list)
    coupon_code: str = ""
    payment_method: str = PAYMENT_METHODS[0]
    card_last4: str = ""
    order_mode: str = "Standart Sipariş"

    def add_item(self, item: OrderItem) -> None:
        for existing in self.items:
            if (
                existing.name == item.name
                and existing.details == item.details
                and existing.unit_price == item.unit_price
            ):
                existing.quantity += item.quantity
                return
        self.items.append(item)

    def remove_item(self, index: int) -> Optional[OrderItem]:
        if 0 <= index < len(self.items):
            return self.items.pop(index)
        return None

    def update_quantity(self, index: int, delta: int) -> Optional[int]:
        if 0 <= index < len(self.items):
            new_qty = self.items[index].quantity + delta
            if new_qty <= 0:
                self.items.pop(index)
                return 0
            self.items[index].quantity = min(50, new_qty)
            return self.items[index].quantity
        return None

    @property
    def total_item_count(self) -> int:
        return sum(item.quantity for item in self.items)

    @property
    def items_subtotal(self) -> float:
        return round(sum(item.subtotal for item in self.items), 2)

    @property
    def discount_amount(self) -> float:
        code = self.coupon_code.strip().upper()
        if not code or code not in COUPONS or self.items_subtotal <= 0:
            return 0.0
        kind, value, _ = COUPONS[code]
        if kind == "percent":
            return round(self.items_subtotal * (value / 100.0), 2)
        return round(min(self.items_subtotal, value), 2)

    @property
    def grand_total(self) -> float:
        total = max(0.0, self.items_subtotal - self.discount_amount) + max(0.0, self.tip_amount)
        return round(total, 2)

    def apply_coupon(self, code: str) -> tuple[bool, str]:
        normalized = code.strip().upper()
        if not normalized:
            self.coupon_code = ""
            return True, "Kupon kodu temizlendi."
        if normalized in COUPONS:
            self.coupon_code = normalized
            return True, f"'{normalized}' kuponu geçerli: {COUPONS[normalized][2]}"
        return False, (
            f"'{normalized}' geçersiz kupon kodu. "
            "Örnek kuponlar: PIZZA10, ERISIM20, HOSGELDIN"
        )

    def completion_percent(self) -> int:
        """Formun tamamlanma oranını %0-%100 arasında hesaplar."""
        score = 0
        if len(self.full_name.strip()) >= 3:
            score += 20
        if self._is_valid_phone(self.phone):
            score += 20
        if len(self.address.strip()) >= 10:
            score += 20
        if len(self.items) > 0:
            score += 25
        if self.branch.strip():
            score += 5
        if self.delivery_date and self.delivery_time:
            score += 5
        if self.payment_method:
            score += 5
        return min(100, score)

    @staticmethod
    def _is_valid_phone(phone: str) -> bool:
        digits = re.sub(r"\D", "", phone)
        return 10 <= len(digits) <= 13

    def validate(self) -> Optional[tuple[int, str, str]]:
        """
        Siparişi doğrular.
        Hata varsa (sekme_indeksi, hedef_kontrol_anahtarı, hata_mesajı) döndürür.
        Geçerliyse None döndürür.
        """
        if len(self.full_name.strip()) < 3:
            return (
                0,
                "full_name",
                "Lütfen en az 3 karakterden oluşan Ad Soyad bilginizi girin.",
            )
        if not self._is_valid_phone(self.phone):
            return (
                0,
                "phone",
                "Lütfen geçerli bir telefon numarası girin (ör. 0532 123 45 67).",
            )
        if self.email.strip() and "@" not in self.email:
            return (
                0,
                "email",
                "E-posta adresi geçerli görünmüyor. '@' işareti içermelidir veya boş bırakılabilir.",
            )
        if len(self.address.strip()) < 10:
            return (
                0,
                "address",
                "Lütfen en az 10 karakter uzunluğunda açık teslimat adresinizi yazın.",
            )
        if self.wants_invoice and len(re.sub(r"\D", "", self.tax_no)) < 10:
            return (
                0,
                "tax_no",
                "Kurumsal fatura seçili. Lütfen en az 10 haneli Vergi veya T.C. Kimlik numarası girin.",
            )
        if not self.items:
            return (
                1,
                "add_pizza_btn",
                "Sepetiniz boş. Lütfen 'Pizza Tasarımı' veya 'Menü Ağacı' sekmesinden en az bir ürün ekleyin.",
            )
        if (
            self.payment_method == "Online Kart ile Ödeme"
            and len(re.sub(r"\D", "", self.card_last4)) != 4
        ):
            return (
                4,
                "card_last4",
                "Online kart ödemesi için güvenlik doğrulaması olarak kartın son 4 hanesini girin (ör. 4242).",
            )
        return None

    def format_receipt(self) -> str:
        """Ekran okuyucuda satır satır rahatça okunabilen sipariş fişi metni üretir."""
        lines = [
            "=== PİZZA SİPARİŞ FİŞİ ===",
            f"Sipariş Modu : {self.order_mode}",
            f"Müşteri      : {self.full_name or '(Girilmedi)'}",
            f"Telefon      : {self.phone or '(Girilmedi)'}",
            f"E-posta      : {self.email or '(Belirtilmedi)'}",
            f"İlçe/Mahalle : {self.district}",
            f"Adres        : {self.address or '(Girilmedi)'}",
            f"Şube         : {self.branch}",
            f"Teslimat     : {self.delivery_date} saat {self.delivery_time} "
            f"({'Temassız' if self.contactless else 'Elden'})",
        ]
        if self.excluded_allergens:
            lines.append(f"Alerjen Notu : {', '.join(self.excluded_allergens)} içermesin")
        if self.wants_invoice:
            lines.append(f"Kurumsal Ftr : Evet (Vergi/TC No: {self.tax_no or '-'})")
        if self.gift_note.strip():
            lines.append(
                f"Hediye Notu  : {self.gift_note.strip()} "
                f"[Renk: {self.gift_color_name}, Yazı Tipi: {self.gift_font_desc}]"
            )

        lines.append("")
        lines.append("--- SEPETTEKİ ÜRÜNLER ---")
        if not self.items:
            lines.append("(Sepet şu an boş)")
        else:
            for i, item in enumerate(self.items, start=1):
                lines.append(
                    f"{i}. {item.name} x{item.quantity} — {format_tl(item.subtotal)}"
                )
                if item.details:
                    lines.append(f"   Özellikler: {item.details}")

        lines.append("")
        lines.append("--- ÖDEME ÖZETİ ---")
        lines.append(f"Ara Toplam   : {format_tl(self.items_subtotal)}")
        if self.discount_amount > 0:
            lines.append(
                f"İndirim ({self.coupon_code}) : -{format_tl(self.discount_amount)}"
            )
        if self.tip_amount > 0:
            lines.append(f"Kurye Bahşişi: {format_tl(self.tip_amount)}")
        lines.append(f"GENEL TOPLAM : {format_tl(self.grand_total)}")
        lines.append(f"Ödeme Yöntemi: {self.payment_method}")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        data = dataclasses.asdict(self)
        data["items"] = [item.to_dict() for item in self.items]
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "OrderState":
        items = [OrderItem.from_dict(x) for x in data.get("items", [])]
        valid_fields = {f.name for f in dataclasses.fields(cls)}
        filtered = {k: v for k, v in data.items() if k in valid_fields and k != "items"}
        state = cls(**filtered)
        state.items = items
        return state


# =============================================================================
# 2. ERİŞİLEBİLİRLİK VE EĞİTİM KATMANI (UIA ANONS + BİLEŞEN REHBERİ)
# =============================================================================


class UIAAnnouncer:
    """
    Windows 10/11 üzerinde UIAutomationCore.dll (UiaRaiseNotificationEvent)
    kullanarak NVDA, JAWS ve Ekran Okuyucusu'na sıfır ek bağımlılıkla canlı
    bildirim gönderir. Desteklenmeyen platformlarda sessizce devre dışı kalır.
    """

    NOTIFICATION_KIND_ACTION_COMPLETED = 2
    NOTIFICATION_PROCESSING_MOST_RECENT = 2

    def __init__(self) -> None:
        self.enabled: bool = True
        self._available: bool = False
        self._uia = None
        self._oleaut = None
        self._init_win32()

    def _init_win32(self) -> None:
        if sys.platform != "win32":
            return
        try:
            uia = ctypes.windll.UIAutomationCore
            oleaut = ctypes.windll.oleaut32

            uia.UiaHostProviderFromHwnd.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_void_p),
            ]
            uia.UiaHostProviderFromHwnd.restype = ctypes.c_long

            uia.UiaRaiseNotificationEvent.argtypes = [
                ctypes.c_void_p,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_void_p,
                ctypes.c_void_p,
            ]
            uia.UiaRaiseNotificationEvent.restype = ctypes.c_long

            oleaut.SysAllocString.argtypes = [ctypes.c_wchar_p]
            oleaut.SysAllocString.restype = ctypes.c_void_p

            oleaut.SysFreeString.argtypes = [ctypes.c_void_p]
            oleaut.SysFreeString.restype = None

            self._uia = uia
            self._oleaut = oleaut
            self._available = True
        except Exception:
            self._available = False

    @property
    def is_available(self) -> bool:
        return self._available

    def announce(
        self,
        window: wx.Window,
        message: str,
        activity_id: str = "PizzaOrderUpdate",
    ) -> bool:
        """Verilen pencere üzerinden ekran okuyucuya canlı bildirim gönderir."""
        if not self.enabled or not self._available or not message or not window:
            return False
        hwnd = window.GetHandle()
        if not hwnd:
            return False

        provider = ctypes.c_void_p()
        bstr_msg = None
        bstr_act = None
        try:
            hr = self._uia.UiaHostProviderFromHwnd(
                ctypes.c_void_p(hwnd), ctypes.byref(provider)
            )
            if hr != 0 or not provider.value:
                return False

            bstr_msg = self._oleaut.SysAllocString(message)
            bstr_act = self._oleaut.SysAllocString(activity_id)

            hr_raise = self._uia.UiaRaiseNotificationEvent(
                provider,
                self.NOTIFICATION_KIND_ACTION_COMPLETED,
                self.NOTIFICATION_PROCESSING_MOST_RECENT,
                bstr_msg,
                bstr_act,
            )
            return hr_raise == 0
        except Exception:
            return False
        finally:
            if bstr_msg:
                self._oleaut.SysFreeString(bstr_msg)
            if bstr_act:
                self._oleaut.SysFreeString(bstr_act)
            if provider.value:
                try:
                    vtable_ptr = ctypes.cast(
                        provider, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))
                    )
                    release_fn = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)(
                        vtable_ptr.contents[2]
                    )
                    release_fn(provider)
                except Exception:
                    pass


@dataclasses.dataclass
class ComponentHelp:
    """Bir arayüz bileşeninin eğitim rehberi bilgilerini taşır."""

    title: str
    control_type: str
    short_hint: str
    keyboard_guide: str
    purpose: str


class HelpRegistry:
    """
    Uygulamadaki tüm bileşenlerin eğitim ipuçlarını yönetir.
    Odaklanma olayında durum çubuğunu günceller ve F1 tuşuyla ayrıntılı rehber sunar.
    """

    def __init__(self, on_hint_change: Callable[[str], None]) -> None:
        self._entries: dict[int, ComponentHelp] = {}
        self._on_hint_change = on_hint_change
        self.learning_mode: bool = True
        self.verbose_hints: bool = True

    def register(
        self,
        ctrl: wx.Window,
        title: str,
        control_type: str,
        short_hint: str,
        keyboard_guide: str,
        purpose: str,
    ) -> None:
        entry = ComponentHelp(
            title=title,
            control_type=control_type,
            short_hint=short_hint,
            keyboard_guide=keyboard_guide,
            purpose=purpose,
        )
        self._entries[ctrl.GetId()] = entry
        ctrl.SetHelpText(f"{title} ({control_type}): {short_hint}")
        ctrl.Bind(wx.EVT_SET_FOCUS, self._make_focus_handler(entry))

        # Bileşik kontrollerin (örn. SearchCtrl, CollapsiblePane, RadioBox,
        # SpinCtrl) iç alt pencereleri odaklandığında da ipucu gösterilsin.
        for child in ctrl.GetChildren():
            if child.GetId() not in self._entries:
                self._entries[child.GetId()] = entry
                child.Bind(wx.EVT_SET_FOCUS, self._make_focus_handler(entry))

    def _make_focus_handler(self, entry: ComponentHelp) -> Callable[[wx.FocusEvent], None]:
        def handler(event: wx.FocusEvent) -> None:
            if self.learning_mode:
                if self.verbose_hints:
                    text = f"[{entry.control_type}] {entry.title}: {entry.short_hint} (Ayrıntı: F1)"
                else:
                    text = f"[{entry.control_type}] {entry.title} (F1)"
                self._on_hint_change(text)
            event.Skip()

        return handler

    def lookup(self, ctrl: Optional[wx.Window]) -> Optional[ComponentHelp]:
        """Odaktaki kontrolden yukarı doğru tarayarak kayıtlı rehberi bulur."""
        curr = ctrl
        while curr is not None:
            if curr.GetId() in self._entries:
                return self._entries[curr.GetId()]
            curr = curr.GetParent()
        return None

    def unique_entries(self) -> list[ComponentHelp]:
        seen: set[tuple[str, str]] = set()
        result: list[ComponentHelp] = []
        for entry in self._entries.values():
            key = (entry.title, entry.control_type)
            if key not in seen:
                seen.add(key)
                result.append(entry)
        return result


# =============================================================================
# 3. ÖZEL ERİŞİLEBİLİR DİYALOGLAR (F1 REHBER, F2 KISAYOLLAR)
# =============================================================================


class ComponentHelpDialog(wx.Dialog):
    """F1 ile açılan, odaktaki bileşenin erişilebilir ayrıntılı rehberi."""

    def __init__(self, parent: wx.Window, info: ComponentHelp) -> None:
        super().__init__(
            parent,
            title=f"Bileşen Rehberi — {info.title}",
            size=(560, 360),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)

        heading = wx.StaticText(panel, label=f"{info.title} ({info.control_type})")
        font = heading.GetFont()
        font.MakeBold()
        font.SetPointSize(font.GetPointSize() + 1)
        heading.SetFont(font)
        sizer.Add(heading, 0, wx.ALL | wx.EXPAND, 10)

        body = (
            f"Bileşen Adı       : {info.title}\n"
            f"İşletim Sistemi   : {info.control_type}\n\n"
            f"Ne İşe Yarar?\n{info.purpose}\n\n"
            f"Klavye ile Nasıl Kullanılır?\n{info.keyboard_guide}\n\n"
            f"Kısa İpucu:\n{info.short_hint}\n\n"
            "Not: Bu pencereyi kapatmak ve önceki bileşene dönmek için Escape tuşuna basın."
        )
        txt = wx.TextCtrl(
            panel,
            value=body,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP,
        )
        txt.SetName("Bileşen rehberi açıklaması")
        txt.SetInsertionPoint(0)
        sizer.Add(txt, 1, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 10)

        close_btn = wx.Button(panel, wx.ID_CLOSE, "&Kapat (Esc)")
        close_btn.SetDefault()
        close_btn.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(wx.ID_CLOSE))
        sizer.Add(close_btn, 0, wx.ALIGN_RIGHT | wx.RIGHT | wx.BOTTOM, 10)

        panel.SetSizer(sizer)
        self.SetEscapeId(wx.ID_CLOSE)
        self.CentreOnParent()
        wx.CallAfter(txt.SetFocus)


class ShortcutsDialog(wx.Dialog):
    """F2 ile açılan global klavye kısayolları ve bileşen haritası diyaloğu."""

    def __init__(self, parent: wx.Window, entries: list[ComponentHelp]) -> None:
        super().__init__(
            parent,
            title="Klavye Kısayolları ve Bileşen Haritası",
            size=(640, 480),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)

        lines = [
            "=== GENEL KLAVYE KISAYOLLARI ===",
            "Tab / Shift+Tab       : Sonraki / Önceki bileşene geç",
            "Ctrl+Tab              : Sonraki sekmeye (Notebook) geç",
            "Ctrl+Shift+Tab        : Önceki sekmeye geç",
            "F1                    : Odaktaki bileşen için ayrıntılı rehberi aç",
            "F2                    : Bu kısayollar ve bileşen listesini aç",
            "F6                    : Sekme çubuğu ile sekme içeriği arasında geç",
            "Alt                   : Menü çubuğunu etkinleştir",
            "Shift+F10 / Apps Tuşu : Sepet ve Menü Ağacında bağlam menüsünü aç",
            "Ctrl+N                : Yeni sipariş (formu sıfırla)",
            "Ctrl+O                : Kayıtlı sipariş dosyasını (.json) yükle",
            "Ctrl+S                : Sipariş fişini (.txt veya .json) kaydet",
            "Ctrl+K                : İndirim kuponu gir (Örnek: PIZZA10, ERISIM20)",
            "Ctrl+Enter            : Siparişi doğrula ve gönder",
            "NVDA+End / Ins+PgDn   : Durum çubuğunu (eğitim ipucu ve toplam) oku",
            "",
            f"=== BU UYGULAMADAKİ BİLEŞENLER ({len(entries)} kayıtlı kontrol) ===",
        ]
        for idx, item in enumerate(entries, start=1):
            lines.append(f"{idx:02d}. {item.title} — [{item.control_type}]")
            lines.append(f"    İpucu: {item.short_hint}")

        txt = wx.TextCtrl(
            panel,
            value="\n".join(lines),
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP,
        )
        txt.SetName("Klavye kısayolları ve bileşen listesi")
        txt.SetInsertionPoint(0)
        sizer.Add(txt, 1, wx.ALL | wx.EXPAND, 10)

        close_btn = wx.Button(panel, wx.ID_CLOSE, "&Kapat (Esc)")
        close_btn.SetDefault()
        close_btn.Bind(wx.EVT_BUTTON, lambda _e: self.EndModal(wx.ID_CLOSE))
        sizer.Add(close_btn, 0, wx.ALIGN_RIGHT | wx.RIGHT | wx.BOTTOM, 10)

        panel.SetSizer(sizer)
        self.SetEscapeId(wx.ID_CLOSE)
        self.CentreOnParent()
        wx.CallAfter(txt.SetFocus)


# =============================================================================
# 4. SEKME PANELLERİ (5 MANTIKSAL SİPARİŞ ADIMI)
# =============================================================================


class CustomerTab(wx.ScrolledWindow):
    """
    Sekme 1: Müşteri & Adres Bilgileri.
    Bileşenler: StaticBox, TextCtrl (tek satır, şifre, çok satırlı), ComboBox,
    CollapsiblePane, CheckBox, ColourDialog, FontDialog, Button.
    """

    def __init__(self, parent: wx.Window, frame: "PizzaOrderFrame") -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self.SetScrollRate(0, 12)
        self.frame = frame
        self._build_ui()

    def _build_ui(self) -> None:
        root = wx.BoxSizer(wx.VERTICAL)

        # --- İletişim Bilgileri Grubu (StaticBox) ---
        contact_box = wx.StaticBox(self, label="İletişim ve Kimlik Bilgileri")
        contact_sizer = wx.StaticBoxSizer(contact_box, wx.VERTICAL)
        grid = wx.FlexGridSizer(cols=2, vgap=8, hgap=12)
        grid.AddGrowableCol(1, 1)

        lbl_name = wx.StaticText(self, label="&Ad Soyad (Zorunlu):")
        self.name_ctrl = wx.TextCtrl(self)
        self.name_ctrl.SetName("Ad Soyad (Zorunlu)")
        self.name_ctrl.SetHint("Örn. Ayşe Yılmaz")
        grid.Add(lbl_name, 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.name_ctrl, 1, wx.EXPAND)

        lbl_phone = wx.StaticText(self, label="&Telefon (Zorunlu):")
        self.phone_ctrl = wx.TextCtrl(self)
        self.phone_ctrl.SetName("Telefon Numarası (Zorunlu)")
        self.phone_ctrl.SetHint("Örn. 0532 123 45 67")
        grid.Add(lbl_phone, 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.phone_ctrl, 1, wx.EXPAND)

        lbl_email = wx.StaticText(self, label="&E-posta:")
        self.email_ctrl = wx.TextCtrl(self)
        self.email_ctrl.SetName("E-posta Adresi")
        self.email_ctrl.SetHint("Örn. ayse@ornek.com")
        grid.Add(lbl_email, 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.email_ctrl, 1, wx.EXPAND)

        lbl_pin = wx.StaticText(self, label="Apartman Kapı &Şifresi / Üye PIN:")
        self.pin_ctrl = wx.TextCtrl(self, style=wx.TE_PASSWORD)
        self.pin_ctrl.SetName("Apartman Kapı Şifresi veya Üye PIN (Maskeli Şifre Alanı)")
        grid.Add(lbl_pin, 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.pin_ctrl, 1, wx.EXPAND)

        contact_sizer.Add(grid, 1, wx.ALL | wx.EXPAND, 8)
        root.Add(contact_sizer, 0, wx.ALL | wx.EXPAND, 8)

        # --- Teslimat Adresi Grubu (StaticBox + ComboBox + Multiline TextCtrl) ---
        addr_box = wx.StaticBox(self, label="Teslimat Adresi")
        addr_sizer = wx.StaticBoxSizer(addr_box, wx.VERTICAL)
        addr_grid = wx.FlexGridSizer(cols=2, vgap=8, hgap=12)
        addr_grid.AddGrowableCol(1, 1)

        lbl_district = wx.StaticText(self, label="&İlçe / Mahalle (Seçin veya Yazın):")
        self.district_combo = wx.ComboBox(
            self,
            value=DISTRICTS[0],
            choices=DISTRICTS,
            style=wx.CB_DROPDOWN,
        )
        self.district_combo.SetName("İlçe veya Mahalle (Düzenlenebilir Açılır Kutu)")
        addr_grid.Add(lbl_district, 0, wx.ALIGN_CENTER_VERTICAL)
        addr_grid.Add(self.district_combo, 1, wx.EXPAND)

        lbl_addr = wx.StaticText(self, label="Açık Adres &ve Tarif (Zorunlu):")
        self.address_ctrl = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE,
            size=(-1, 78),
        )
        self.address_ctrl.SetName("Açık Adres ve Tarif (Çok Satırlı Metin Kutusu)")
        addr_grid.Add(lbl_addr, 0, wx.ALIGN_TOP | wx.TOP, 4)
        addr_grid.Add(self.address_ctrl, 1, wx.EXPAND)

        addr_sizer.Add(addr_grid, 1, wx.ALL | wx.EXPAND, 8)
        root.Add(addr_sizer, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        # --- Açılır / Kapanır Panel (CollapsiblePane): Kurumsal Fatura & Hediye Kartı ---
        self.extra_pane = wx.CollapsiblePane(
            self,
            label="&Kurumsal Fatura ve Hediye Kartı Ayarları (Aç / Kapat)",
            style=wx.CP_DEFAULT_STYLE | wx.CP_NO_TLW_RESIZE,
        )
        self.extra_pane.SetName("Kurumsal Fatura ve Hediye Kartı Açılır Paneli")
        pane_win = self.extra_pane.GetPane()
        pane_sizer = wx.BoxSizer(wx.VERTICAL)

        self.invoice_chk = wx.CheckBox(pane_win, label="Kurumsal &Fatura İstiyorum")
        self.invoice_chk.SetName("Kurumsal Fatura İstiyorum")
        pane_sizer.Add(self.invoice_chk, 0, wx.ALL, 6)

        inv_row = wx.BoxSizer(wx.HORIZONTAL)
        lbl_tax = wx.StaticText(pane_win, label="Vergi / T.C. Kimlik No:")
        self.tax_ctrl = wx.TextCtrl(pane_win)
        self.tax_ctrl.SetName("Vergi veya T.C. Kimlik Numarası")
        self.tax_ctrl.Enable(False)
        inv_row.Add(lbl_tax, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        inv_row.Add(self.tax_ctrl, 1, wx.EXPAND)
        pane_sizer.Add(inv_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 6)

        pane_sizer.Add(wx.StaticLine(pane_win), 0, wx.EXPAND | wx.ALL, 6)

        gift_row = wx.BoxSizer(wx.HORIZONTAL)
        lbl_gift = wx.StaticText(pane_win, label="Hediye Kartı Notu:")
        self.gift_note_ctrl = wx.TextCtrl(pane_win)
        self.gift_note_ctrl.SetName("Hediye Kartı Notu")
        self.gift_note_ctrl.SetHint("Örn. Afiyet olsun!")
        gift_row.Add(lbl_gift, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        gift_row.Add(self.gift_note_ctrl, 1, wx.EXPAND)
        pane_sizer.Add(gift_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 6)

        style_row = wx.BoxSizer(wx.HORIZONTAL)
        self.color_btn = wx.Button(pane_win, label="Kart &Rengi Seç...")
        self.color_btn.SetName("Hediye Kartı Rengi Seç (Renk Diyaloğu)")
        self.color_summary = wx.TextCtrl(
            pane_win,
            value=self.frame.state.gift_color_name,
            style=wx.TE_READONLY,
        )
        self.color_summary.SetName("Seçilen Hediye Kartı Rengi")

        self.font_btn = wx.Button(pane_win, label="Yazı Ti&pi Seç...")
        self.font_btn.SetName("Hediye Notu Yazı Tipi Seç (Yazı Tipi Diyaloğu)")
        self.font_summary = wx.TextCtrl(
            pane_win,
            value=self.frame.state.gift_font_desc,
            style=wx.TE_READONLY,
        )
        self.font_summary.SetName("Seçilen Hediye Notu Yazı Tipi")

        style_row.Add(self.color_btn, 0, wx.RIGHT, 6)
        style_row.Add(self.color_summary, 1, wx.RIGHT, 12)
        style_row.Add(self.font_btn, 0, wx.RIGHT, 6)
        style_row.Add(self.font_summary, 1)
        pane_sizer.Add(style_row, 0, wx.ALL | wx.EXPAND, 6)

        pane_win.SetSizer(pane_sizer)
        root.Add(self.extra_pane, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        self.SetSizer(root)
        self._bind_events()
        self._register_help()

    def _bind_events(self) -> None:
        self.name_ctrl.Bind(wx.EVT_TEXT, self._on_field_change)
        self.phone_ctrl.Bind(wx.EVT_TEXT, self._on_field_change)
        self.email_ctrl.Bind(wx.EVT_TEXT, self._on_field_change)
        self.pin_ctrl.Bind(wx.EVT_TEXT, self._on_field_change)
        self.district_combo.Bind(wx.EVT_COMBOBOX, self._on_field_change)
        self.district_combo.Bind(wx.EVT_TEXT, self._on_field_change)
        self.address_ctrl.Bind(wx.EVT_TEXT, self._on_field_change)
        self.invoice_chk.Bind(wx.EVT_CHECKBOX, self._on_invoice_toggle)
        self.tax_ctrl.Bind(wx.EVT_TEXT, self._on_field_change)
        self.gift_note_ctrl.Bind(wx.EVT_TEXT, self._on_field_change)
        self.extra_pane.Bind(wx.EVT_COLLAPSIBLEPANE_CHANGED, self._on_pane_toggle)
        self.color_btn.Bind(wx.EVT_BUTTON, self._on_pick_color)
        self.font_btn.Bind(wx.EVT_BUTTON, self._on_pick_font)

    def _register_help(self) -> None:
        reg = self.frame.help_registry
        reg.register(
            self.name_ctrl,
            "Ad Soyad",
            "Tek Satırlı Metin Kutusu (TextCtrl)",
            "Adınızı yazın. Home/End ve Ctrl+Ok ile metinde gezinebilirsiniz.",
            "Doğrudan yazın. Sol/Sağ Ok harf, Ctrl+Sol/Sağ Ok kelime atlar. Shift+Ok metin seçer.",
            "Siparişi teslim alacak kişinin adını ve soyadını girmenizi sağlar (zorunlu alan).",
        )
        reg.register(
            self.phone_ctrl,
            "Telefon Numarası",
            "Tek Satırlı Metin Kutusu (TextCtrl)",
            "En az 10 haneli telefon numaranızı girin.",
            "Rakamları yazın. Hatalı girişte Siparişi Gönder aşamasında bu alana geri odaklanılır.",
            "Kuryenin size ulaşabilmesi için telefon numaranızı alır.",
        )
        reg.register(
            self.email_ctrl,
            "E-posta Adresi",
            "Tek Satırlı Metin Kutusu (TextCtrl)",
            "İsteğe bağlı e-posta adresinizi yazın.",
            "Standart metin düzenleme tuşları geçerlidir; boş bırakılabilir.",
            "Sipariş onay bilgisi için isteğe bağlı e-posta adresini alır.",
        )
        reg.register(
            self.pin_ctrl,
            "Kapı Şifresi / Üye PIN",
            "Şifre / Maskeli Metin Kutusu (TextCtrl TE_PASSWORD)",
            "Yazılan karakterler ekranda yıldız/nokta olarak gizlenir.",
            "Standart metin kutusu gibi yazılır ancak ekran okuyucu karakterleri 'yıldız' olarak okur.",
            "Şifre ve gizli PIN alanlarının ekran okuyucuda nasıl davrandığını öğretir.",
        )
        reg.register(
            self.district_combo,
            "İlçe / Mahalle",
            "Düzenlenebilir Açılır Kutu (ComboBox)",
            "Yukarı/Aşağı Ok ile listeden seçebilir veya yeni mahalle adı yazabilirsiniz.",
            "Alt+Aşağı Ok listeyi açar, Yukarı/Aşağı Ok seçim yapar. Ayrıca serbest metin de yazabilirsiniz (Choice bileşeninden farkı budur).",
            "Hem önceden tanımlı seçenekleri hem serbest metin girişini destekleyen ComboBox kontrolünü öğretir.",
        )
        reg.register(
            self.address_ctrl,
            "Açık Adres ve Tarif",
            "Çok Satırlı Metin Kutusu (TextCtrl TE_MULTILINE)",
            "Enter ile yeni satıra geçebilir, Yukarı/Aşağı Ok ile satırları okuyabilirsiniz.",
            "Enter yeni satır ekler. Bir sonraki bileşene geçmek için Tab tuşunu kullanın.",
            "Birden fazla satırdan oluşan açık adres ve kapı tarifini yazmanızı sağlar.",
        )
        reg.register(
            self.extra_pane,
            "Kurumsal Fatura ve Hediye Kartı Paneli",
            "Açılır / Kapanır Panel (CollapsiblePane)",
            "Space veya Enter ile ek ayarlar bölümünü açıp kapatabilirsiniz.",
            "Odaktayken Space veya Enter tuşuna basıldığında altındaki gizli alanlar görünür/gizlenir.",
            "Gelişmiş veya isteğe bağlı ayarları gizleyip gösteren işletim sistemi açılır panelini öğretir.",
        )
        reg.register(
            self.invoice_chk,
            "Kurumsal Fatura İstiyorum",
            "Onay Kutusu (CheckBox)",
            "Space ile işaretleyin; işaretlenince Vergi No alanı etkinleşir.",
            "Space tuşu seçili / seçili değil durumunu değiştirir.",
            "Başka bir alanı koşullu olarak etkinleştiren standart 2 durumlu onay kutusunu gösterir.",
        )
        reg.register(
            self.tax_ctrl,
            "Vergi / T.C. Kimlik Numarası",
            "Koşullu Metin Kutusu (TextCtrl)",
            "Kurumsal fatura onay kutusu işaretliyken etkinleşir.",
            "En az 10 rakam girin. Devre dışıyken Tab döngüsünde atlanır.",
            "Bir onay kutusuna bağlı olarak etkinleştirilen/devre dışı bırakılan alanı öğretir.",
        )
        reg.register(
            self.gift_note_ctrl,
            "Hediye Kartı Notu",
            "Tek Satırlı Metin Kutusu (TextCtrl)",
            "Siparişle birlikte gönderilecek kısa hediye notunuzu yazın.",
            "Serbest metin yazabilirsiniz; boş bırakılabilir.",
            "Hediye kartı metnini girmenizi sağlar.",
        )
        reg.register(
            self.color_btn,
            "Hediye Kartı Rengi Seç",
            "Düğme + Renk Seçici Diyaloğu (Button + ColourDialog)",
            "Space veya Enter ile standart Windows Renk Seçici penceresini açar.",
            "Açılan Renk diyaloğunda ok tuşlarıyla renk seçip Enter ile onaylayın, Escape ile iptal edin.",
            "İşletim sisteminin standart Renk Seçici (ColourDialog) penceresini deneyimlemenizi sağlar.",
        )
        reg.register(
            self.color_summary,
            "Seçilen Renk Özeti",
            "Salt Okunur Metin Kutusu (TextCtrl TE_READONLY)",
            "Seçilen rengin adını ve kodunu ok tuşlarıyla okuyabilirsiniz.",
            "Düzenlenemez; Sol/Sağ Ok veya Ctrl+C ile içeriği inceleyip kopyalayabilirsiniz.",
            "Renk diyaloğundan seçilen değerin metinsel karşılığını erişilebilir biçimde gösterir.",
        )
        reg.register(
            self.font_btn,
            "Yazı Tipi Seç",
            "Düğme + Yazı Tipi Diyaloğu (Button + FontDialog)",
            "Space veya Enter ile standart Windows Yazı Tipi penceresini açar.",
            "Açılan diyaloğun Yazı Tipi, Stil ve Boyut listelerinde Tab ve ok tuşlarıyla gezinin.",
            "İşletim sisteminin standart Yazı Tipi (FontDialog) penceresini öğretir.",
        )
        reg.register(
            self.font_summary,
            "Seçilen Yazı Tipi Özeti",
            "Salt Okunur Metin Kutusu (TextCtrl TE_READONLY)",
            "Seçilen yazı tipi adını ve boyutunu gösterir.",
            "Düzenlenemez; ok tuşlarıyla karakter karakter inceleyebilirsiniz.",
            "Yazı Tipi diyaloğundan seçilen stilin metinsel özetini sunar.",
        )

    def _on_field_change(self, _event: wx.Event) -> None:
        self.sync_to_state()
        self.frame.refresh_summary_and_progress()

    def _on_invoice_toggle(self, _event: wx.CommandEvent) -> None:
        checked = self.invoice_chk.GetValue()
        self.tax_ctrl.Enable(checked)
        self.sync_to_state()
        self.frame.refresh_summary_and_progress()
        msg = (
            "Kurumsal fatura etkinleştirildi. Vergi numarası alanı açıldı."
            if checked
            else "Kurumsal fatura kapatıldı."
        )
        self.frame.announce(msg)

    def _on_pane_toggle(self, _event: wx.CollapsiblePaneEvent) -> None:
        self.Layout()
        self.FitInside()
        expanded = self.extra_pane.IsExpanded()
        self.frame.announce(
            "Kurumsal fatura ve hediye kartı bölümü açıldı."
            if expanded
            else "Kurumsal fatura ve hediye kartı bölümü kapatıldı."
        )

    def _on_pick_color(self, _event: wx.CommandEvent) -> None:
        data = wx.ColourData()
        data.SetChooseFull(True)
        col = wx.Colour()
        if col.Set(self.frame.state.gift_color_hex):
            data.SetColour(col)
        with wx.ColourDialog(self.frame, data) as dlg:
            dlg.SetTitle("Hediye Kartı Rengini Seçin")
            if dlg.ShowModal() == wx.ID_OK:
                chosen = dlg.GetColourData().GetColour()
                hex_code = chosen.GetAsString(wx.C2S_HTML_SYNTAX)
                friendly = self._describe_color(chosen)
                self.frame.state.gift_color_hex = hex_code
                self.frame.state.gift_color_name = f"{friendly} ({hex_code})"
                self.color_summary.SetValue(self.frame.state.gift_color_name)
                self.frame.refresh_summary_and_progress()
                self.frame.announce(
                    f"Hediye kartı rengi seçildi: {self.frame.state.gift_color_name}"
                )

    @staticmethod
    def _describe_color(col: wx.Colour) -> str:
        r, g, b = col.Red(), col.Green(), col.Blue()
        if r > 220 and g > 220 and b > 220:
            return "Beyaz"
        if r < 40 and g < 40 and b < 40:
            return "Siyah"
        if r >= g and r >= b:
            return "Sarımsı / Turuncu" if g > 140 else "Kırmızı Tonu"
        if g >= r and g >= b:
            return "Yeşil Tonu"
        return "Mavi / Mor Tonu"

    def _on_pick_font(self, _event: wx.CommandEvent) -> None:
        data = wx.FontData()
        data.EnableEffects(True)
        with wx.FontDialog(self.frame, data) as dlg:
            dlg.SetTitle("Hediye Notu Yazı Tipini Seçin")
            if dlg.ShowModal() == wx.ID_OK:
                font = dlg.GetFontData().GetChosenFont()
                weight = "Kalın" if font.GetWeight() == wx.FONTWEIGHT_BOLD else "Normal"
                style = "İtalik" if font.GetStyle() == wx.FONTSTYLE_ITALIC else ""
                extras = " ".join(x for x in (weight, style) if x)
                desc = f"{font.GetFaceName()}, {font.GetPointSize()} pt ({extras})"
                self.frame.state.gift_font_desc = desc
                self.font_summary.SetValue(desc)
                self.frame.refresh_summary_and_progress()
                self.frame.announce(f"Yazı tipi seçildi: {desc}")

    def sync_to_state(self) -> None:
        s = self.frame.state
        s.full_name = self.name_ctrl.GetValue()
        s.phone = self.phone_ctrl.GetValue()
        s.email = self.email_ctrl.GetValue()
        s.door_pin = self.pin_ctrl.GetValue()
        s.district = self.district_combo.GetValue()
        s.address = self.address_ctrl.GetValue()
        s.wants_invoice = self.invoice_chk.GetValue()
        s.tax_no = self.tax_ctrl.GetValue()
        s.gift_note = self.gift_note_ctrl.GetValue()

    def load_from_state(self) -> None:
        s = self.frame.state
        self.name_ctrl.ChangeValue(s.full_name)
        self.phone_ctrl.ChangeValue(s.phone)
        self.email_ctrl.ChangeValue(s.email)
        self.pin_ctrl.ChangeValue(s.door_pin)
        self.district_combo.SetValue(s.district)
        self.address_ctrl.ChangeValue(s.address)
        self.invoice_chk.SetValue(s.wants_invoice)
        self.tax_ctrl.Enable(s.wants_invoice)
        self.tax_ctrl.ChangeValue(s.tax_no)
        self.gift_note_ctrl.ChangeValue(s.gift_note)
        self.color_summary.ChangeValue(s.gift_color_name)
        self.font_summary.ChangeValue(s.gift_font_desc)

    def get_control_map(self) -> dict[str, wx.Window]:
        return {
            "full_name": self.name_ctrl,
            "phone": self.phone_ctrl,
            "email": self.email_ctrl,
            "tax_no": self.tax_ctrl,
            "address": self.address_ctrl,
        }


class PizzaBuilderTab(wx.ScrolledWindow):
    """
    Sekme 2: Pizza Tasarımı.
    Bileşenler: RadioBox, RadioButton (RB_GROUP), Choice, CheckBox (2 & 3 durumlu),
    CheckListBox, Slider, SpinCtrl, ToggleButton, Button.
    """

    def __init__(self, parent: wx.Window, frame: "PizzaOrderFrame") -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self.SetScrollRate(0, 12)
        self.frame = frame
        self._syncing_packets = False
        self._build_ui()

    def _build_ui(self) -> None:
        root = wx.BoxSizer(wx.VERTICAL)

        # --- Üst Sıra: Boyut (RadioBox) + Hamur (RadioButton) ---
        top_row = wx.BoxSizer(wx.HORIZONTAL)

        size_labels = [f"{name} ({format_tl(price)})" for name, price in PIZZA_SIZES]
        self.size_radiobox = wx.RadioBox(
            self,
            label="Pizza &Boyutu (Radyo Kutusu)",
            choices=size_labels,
            majorDimension=2,
            style=wx.RA_SPECIFY_COLS,
        )
        self.size_radiobox.SetSelection(1)  # Orta
        self.size_radiobox.SetName("Pizza Boyutu")
        top_row.Add(self.size_radiobox, 1, wx.RIGHT | wx.EXPAND, 8)

        dough_box = wx.StaticBox(self, label="Hamur Tipi (Bağımsız Radyo Düğmeleri)")
        dough_sizer = wx.StaticBoxSizer(dough_box, wx.VERTICAL)
        self.dough_radios: list[wx.RadioButton] = []
        for idx, (name, extra) in enumerate(DOUGH_TYPES):
            suffix = f" (+{format_tl(extra)})" if extra > 0 else " (Standart)"
            style = wx.RB_GROUP if idx == 0 else 0
            rb = wx.RadioButton(self, label=f"{name}{suffix}", style=style)
            rb.SetName(f"Hamur Tipi: {name}{suffix}")
            if idx == 1:
                rb.SetValue(True)
            self.dough_radios.append(rb)
            dough_sizer.Add(rb, 0, wx.ALL, 3)
        top_row.Add(dough_sizer, 1, wx.EXPAND)
        root.Add(top_row, 0, wx.ALL | wx.EXPAND, 8)

        # --- Sos (Choice) ve Ekstra Seçenekler (2 Durumlu CheckBox) ---
        mid_row = wx.BoxSizer(wx.HORIZONTAL)

        sauce_box = wx.StaticBox(self, label="Sos ve Ekstra Peynir Seçenekleri")
        sauce_sizer = wx.StaticBoxSizer(sauce_box, wx.VERTICAL)

        sauce_line = wx.BoxSizer(wx.HORIZONTAL)
        lbl_sauce = wx.StaticText(self, label="Pizza S&osu (Seçim Listesi):")
        sauce_choices = [
            f"{name} (+{format_tl(p)})" if p > 0 else name for name, p in SAUCE_TYPES
        ]
        self.sauce_choice = wx.Choice(self, choices=sauce_choices)
        self.sauce_choice.SetSelection(0)
        self.sauce_choice.SetName("Pizza Sosu (Salt Okunur Seçim Kutusu)")
        sauce_line.Add(lbl_sauce, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        sauce_line.Add(self.sauce_choice, 1, wx.EXPAND)
        sauce_sizer.Add(sauce_line, 0, wx.ALL | wx.EXPAND, 6)

        self.extra_cheese_chk = wx.CheckBox(
            self, label=f"Ekstra Mo&zzarella (+{format_tl(EXTRA_CHEESE_PRICE)})"
        )
        self.extra_cheese_chk.SetName("Ekstra Mozzarella")
        self.stuffed_crust_chk = wx.CheckBox(
            self, label=f"Peynir Do&lgulu Kenar (+{format_tl(STUFFED_CRUST_PRICE)})"
        )
        self.stuffed_crust_chk.SetName("Peynir Dolgulu Kenar")
        self.oregano_chk = wx.CheckBox(self, label="Üzerine &Kekik Serpilsin (Ücretsiz)")
        self.oregano_chk.SetValue(True)
        self.oregano_chk.SetName("Üzerine Kekik Serpilsin")

        sauce_sizer.Add(self.extra_cheese_chk, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        sauce_sizer.Add(self.stuffed_crust_chk, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        sauce_sizer.Add(self.oregano_chk, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        mid_row.Add(sauce_sizer, 1, wx.RIGHT | wx.EXPAND, 8)

        # --- 3 Durumlu Onay Kutusu + Alt Kutular ---
        pkt_box = wx.StaticBox(self, label="Ücretsiz Servis Paketleri (3 Durumlu Onay Kutusu)")
        pkt_sizer = wx.StaticBoxSizer(pkt_box, wx.VERTICAL)
        self.all_packets_chk = wx.CheckBox(
            self,
            label="&Tüm Servis Paketlerini Ekle (3 Durumlu)",
            style=wx.CHK_3STATE | wx.CHK_ALLOW_3RD_STATE_FOR_USER,
        )
        self.all_packets_chk.SetName("Tüm Servis Paketlerini Ekle (3 Durumlu Onay Kutusu)")
        pkt_sizer.Add(self.all_packets_chk, 0, wx.ALL, 5)

        self.packet_checks: list[wx.CheckBox] = []
        for idx, pname in enumerate(SERVICE_PACKETS):
            cb = wx.CheckBox(self, label=pname)
            cb.SetName(f"Servis paketi: {pname}")
            cb.SetValue(idx in (0, 3))  # Başlangıçta kısmi (2/4) seçili -> 3. durumu gösterir!
            self.packet_checks.append(cb)
            pkt_sizer.Add(cb, 0, wx.LEFT | wx.BOTTOM, 18)
        self._refresh_master_packet_state()
        mid_row.Add(pkt_sizer, 1, wx.EXPAND)
        root.Add(mid_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        # --- Ek Malzemeler (CheckListBox) + Kaydırıcılar (Slider) ---
        lower_row = wx.BoxSizer(wx.HORIZONTAL)

        top_box = wx.StaticBox(self, label="Ek Malzemeler (Onay Kutulu Liste)")
        top_sizer = wx.StaticBoxSizer(top_box, wx.VERTICAL)
        lbl_top = wx.StaticText(
            self, label="Ek &Malzemeler (Ok tuşlarıyla gezin, Space ile işaretleyin):"
        )
        topping_labels = [f"{name} (+{format_tl(price)})" for name, price in TOPPINGS]
        self.toppings_clb = wx.CheckListBox(self, choices=topping_labels, size=(-1, 135))
        self.toppings_clb.SetName("Ek Malzemeler Onay Kutulu Listesi")
        top_sizer.Add(lbl_top, 0, wx.ALL, 4)
        top_sizer.Add(self.toppings_clb, 1, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 6)
        lower_row.Add(top_sizer, 1, wx.RIGHT | wx.EXPAND, 8)

        slider_box = wx.StaticBox(self, label="Pişirme, Acılık ve Adet Ayarları")
        slider_sizer = wx.StaticBoxSizer(slider_box, wx.VERTICAL)

        self.spice_label = wx.StaticText(self, label="Acılık Derecesi: 2 — Hafif Acı (0-10)")
        self.spice_slider = wx.Slider(
            self,
            value=2,
            minValue=0,
            maxValue=10,
            style=wx.SL_HORIZONTAL | wx.SL_AUTOTICKS,
        )
        self.spice_slider.SetName("Acılık Derecesi Kaydırıcısı (0 ile 10 arası)")
        slider_sizer.Add(self.spice_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 6)
        slider_sizer.Add(self.spice_slider, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 6)

        self.bake_label = wx.StaticText(self, label="Pişme Derecesi: 3 — Standart Pişmiş (1-5)")
        self.bake_slider = wx.Slider(
            self,
            value=3,
            minValue=1,
            maxValue=5,
            style=wx.SL_HORIZONTAL | wx.SL_AUTOTICKS,
        )
        self.bake_slider.SetName("Pişme Derecesi Kaydırıcısı (1 ile 5 arası)")
        slider_sizer.Add(self.bake_label, 0, wx.LEFT | wx.RIGHT | wx.TOP, 4)
        slider_sizer.Add(self.bake_slider, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 6)

        qty_row = wx.BoxSizer(wx.HORIZONTAL)
        lbl_qty = wx.StaticText(self, label="Pizza Aded&i:")
        self.qty_spin = wx.SpinCtrl(self, min=1, max=20, initial=1)
        self.qty_spin.SetName("Pizza Adedi (Sayısal Döndürücü)")
        qty_row.Add(lbl_qty, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        qty_row.Add(self.qty_spin, 0, wx.RIGHT, 12)

        self.express_toggle = wx.ToggleButton(
            self,
            label=f"Ekspres &Fırın (+{format_tl(EXPRESS_BAKE_PRICE)}) [Kapalı]",
        )
        self.express_toggle.SetName("Ekspres Fırın Öncelikli Pişirme Geçiş Düğmesi")
        qty_row.Add(self.express_toggle, 1, wx.EXPAND)
        slider_sizer.Add(qty_row, 0, wx.ALL | wx.EXPAND, 6)

        lower_row.Add(slider_sizer, 1, wx.EXPAND)
        root.Add(lower_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        # --- Alt Aksiyon Çubuğu: Anlık Fiyat + Sepete Ekle ---
        action_row = wx.BoxSizer(wx.HORIZONTAL)
        self.preview_price_txt = wx.TextCtrl(
            self, value="", style=wx.TE_READONLY
        )
        self.preview_price_txt.SetName("Tasarlanan Pizza Anlık Fiyat Özeti")
        self.add_pizza_btn = wx.Button(self, label="Tasarlanan Pizzayı Se&pete Ekle")
        self.add_pizza_btn.SetName("Tasarlanan Pizzayı Sepete Ekle")
        action_row.Add(self.preview_price_txt, 1, wx.RIGHT | wx.ALIGN_CENTER_VERTICAL, 10)
        action_row.Add(self.add_pizza_btn, 0)
        root.Add(action_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        self.SetSizer(root)
        self._update_price_preview()
        self._bind_events()
        self._register_help()

    def _bind_events(self) -> None:
        self.size_radiobox.Bind(wx.EVT_RADIOBOX, lambda _e: self._update_price_preview())
        for rb in self.dough_radios:
            rb.Bind(wx.EVT_RADIOBUTTON, lambda _e: self._update_price_preview())
        self.sauce_choice.Bind(wx.EVT_CHOICE, lambda _e: self._update_price_preview())
        self.extra_cheese_chk.Bind(wx.EVT_CHECKBOX, lambda _e: self._update_price_preview())
        self.stuffed_crust_chk.Bind(wx.EVT_CHECKBOX, lambda _e: self._update_price_preview())
        self.toppings_clb.Bind(wx.EVT_CHECKLISTBOX, lambda _e: self._update_price_preview())
        self.qty_spin.Bind(wx.EVT_SPINCTRL, lambda _e: self._update_price_preview())
        self.express_toggle.Bind(wx.EVT_TOGGLEBUTTON, self._on_express_toggle)
        self.spice_slider.Bind(wx.EVT_SLIDER, self._on_spice_slide)
        self.bake_slider.Bind(wx.EVT_SLIDER, self._on_bake_slide)
        self.all_packets_chk.Bind(wx.EVT_CHECKBOX, self._on_master_packet_toggle)
        for cb in self.packet_checks:
            cb.Bind(wx.EVT_CHECKBOX, self._on_child_packet_toggle)
        self.add_pizza_btn.Bind(wx.EVT_BUTTON, self._on_add_to_cart)

    def _register_help(self) -> None:
        reg = self.frame.help_registry
        reg.register(
            self.size_radiobox,
            "Pizza Boyutu",
            "Radyo Grubu (RadioBox)",
            "Tek bir seçenek seçilir; Ok tuşlarıyla boyut değiştirin.",
            "Tab ile gruba geldikten sonra Yukarı/Aşağı/Sol/Sağ Ok tuşlarıyla seçimi değiştirin.",
            "Birbirini dışlayan seçenekler arasından tek bir seçim yapılmasını sağlayan radyo grubunu öğretir.",
        )
        for rb in self.dough_radios:
            reg.register(
                rb,
                "Hamur Tipi",
                "Bağımsız Radyo Düğmesi (RadioButton)",
                "Grup içinde Yukarı/Aşağı Ok ile hamur tipini seçin.",
                "Radyo grubu tek bir Tab durağı gibi davranır; grup içindeki seçenekler ok tuşlarıyla değişir.",
                "RadioBox yerine StaticBox içinde bağımsız RadioButton grubunun nasıl çalıştığını gösterir.",
            )
        reg.register(
            self.sauce_choice,
            "Pizza Sosu",
            "Açılır Seçim Kutusu (Choice)",
            "Yukarı/Aşağı Ok veya ilk harfe basarak listeden tek sos seçin.",
            "ComboBox'tan farklı olarak yeni metin yazılamaz; sadece tanımlı seçenekler arasında Ok tuşları veya Alt+Aşağı Ok ile seçim yapılır.",
            "Salt-okunur açılır liste (Choice / DropDownList) bileşenini öğretir.",
        )
        reg.register(
            self.extra_cheese_chk,
            "Ekstra Mozzarella",
            "Onay Kutusu (CheckBox)",
            "Space ile işaretleyin veya işareti kaldırın.",
            "Space tuşu onay durumunu değiştirir.",
            "Bağımsız aç/kapa seçenekleri için standart onay kutusunu öğretir.",
        )
        reg.register(
            self.stuffed_crust_chk,
            "Peynir Dolgulu Kenar",
            "Onay Kutusu (CheckBox)",
            "Space ile işaretleyin veya işareti kaldırın.",
            "Space tuşu onay durumunu değiştirir.",
            "Pizzanın kenar dolgusu seçeneğini belirler.",
        )
        reg.register(
            self.oregano_chk,
            "Kekik Seçeneği",
            "Onay Kutusu (CheckBox)",
            "Space ile açıp kapatabilirsiniz.",
            "Space tuşu onay durumunu değiştirir.",
            "Ücretsiz baharat tercihinizi belirler.",
        )
        reg.register(
            self.all_packets_chk,
            "Tüm Servis Paketleri",
            "3 Durumlu Onay Kutusu (CheckBox CHK_3STATE)",
            "Seçili, Seçili Değil veya Kısmi (Belirsiz) olmak üzere 3 durum taşır.",
            "Space tuşuna bastıkça Seçili -> Kısmi -> Seçili Değil döngüsü yaşanır. Alt kutuları değiştirdiğinizde de bu kutu otomatik olarak Kısmi durumuna geçer.",
            "İşletim sistemindeki 'kısmi / belirsiz' (indeterminate / partially checked) onay kutusu durumunu öğretir.",
        )
        for cb in self.packet_checks:
            reg.register(
                cb,
                cb.GetLabel(),
                "Alt Onay Kutusu (CheckBox)",
                "Space ile işaretleyin; üstteki 3 durumlu kutuyla senkron çalışır.",
                "Space tuşu bu paketi açar/kapatır ve üstteki 'Tüm Servis Paketleri' kutusunun durumunu günceller.",
                "Üstteki 3 durumlu onay kutusuna bağlı alt seçeneklerden biridir.",
            )
        reg.register(
            self.toppings_clb,
            "Ek Malzemeler",
            "Onay Kutulu Liste (CheckListBox)",
            "Yukarı/Aşağı Ok ile malzemelerde gezinin, Space ile işaretleyin.",
            "Ok tuşları listede odak hareketi yapar; Space tuşu odaktaki malzemenin onay kutusunu işaretler veya kaldırır.",
            "Hem liste hem onay kutusu özelliklerini birleştiren CheckListBox bileşenini öğretir.",
        )
        reg.register(
            self.spice_slider,
            "Acılık Derecesi",
            "Yatay Kaydırıcı (Slider)",
            "Sol/Sağ Ok ile 1'er, PageUp/PageDown ile hızlı, Home/End ile uç değerlere gidin.",
            "Sağ/Yukarı Ok değeri artırır, Sol/Aşağı Ok azaltır; Home en düşük (0), End en yüksek (10) değere gider.",
            "Sürekli aralıklarda değer seçimi için kullanılan Slider (TrackBar) kontrolünü öğretir.",
        )
        reg.register(
            self.bake_slider,
            "Pişme Derecesi",
            "Yatay Kaydırıcı (Slider)",
            "Sol/Sağ Ok ile 1 (Hafif) ile 5 (Çıtır) arasında seçim yapın.",
            "Ok tuşları, PageUp/PageDown ve Home/End ile değer değiştirilir.",
            "Pizzanın fırın pişme düzeyini belirleyen Slider kontrolüdür.",
        )
        reg.register(
            self.qty_spin,
            "Pizza Adedi",
            "Tam Sayı Döndürücü (SpinCtrl)",
            "Yukarı/Aşağı Ok ile artırıp azaltın veya doğrudan sayı yazın (1-20).",
            "Yukarı Ok artırır, Aşağı Ok azaltır. Sayı tuşlarıyla da doğrudan adet yazabilirsiniz.",
            "Belirli alt/üst sınırlar içinde tam sayı girişi sağlayan SpinCtrl kontrolünü öğretir.",
        )
        reg.register(
            self.express_toggle,
            "Ekspres Fırın",
            "İki Durumlu Geçiş Düğmesi (ToggleButton)",
            "Space veya Enter ile basılı (Açık) / normal (Kapalı) durumunu değiştirin.",
            "Normal düğmeden farkı, basılı kalıp 'basılı / seçili' durumunu ekran okuyucuya bildirmesidir.",
            "Açık/Kapalı durumu taşıyan ToggleButton kontrolünü öğretir.",
        )
        reg.register(
            self.preview_price_txt,
            "Anlık Fiyat Özeti",
            "Salt Okunur Metin Kutusu (TextCtrl TE_READONLY)",
            "Seçimlerinizin anlık birim ve toplam fiyatını okumanızı sağlar.",
            "Ok tuşlarıyla metni inceleyebilirsiniz; düzenlenemez.",
            "Tasarladığınız pizzanın sepete eklenmeden önceki fiyat özetini gösterir.",
        )
        reg.register(
            self.add_pizza_btn,
            "Tasarlanan Pizzayı Sepete Ekle",
            "Standart Düğme (Button)",
            "Space veya Enter (ya da Alt+P) ile pizzayı sepete ekler.",
            "Space veya Enter ile eylemi çalıştırın.",
            "Oluşturduğunuz özel pizzayı Sepet sekmesindeki listeye ekler.",
        )

    def _get_selected_dough_index(self) -> int:
        for idx, rb in enumerate(self.dough_radios):
            if rb.GetValue():
                return idx
        return 0

    def _refresh_master_packet_state(self) -> None:
        self._syncing_packets = True
        try:
            checked_count = sum(1 for cb in self.packet_checks if cb.GetValue())
            if checked_count == 0:
                self.all_packets_chk.Set3StateValue(wx.CHK_UNCHECKED)
            elif checked_count == len(self.packet_checks):
                self.all_packets_chk.Set3StateValue(wx.CHK_CHECKED)
            else:
                self.all_packets_chk.Set3StateValue(wx.CHK_UNDETERMINED)
        finally:
            self._syncing_packets = False

    def _on_master_packet_toggle(self, _event: wx.CommandEvent) -> None:
        if self._syncing_packets:
            return
        self._syncing_packets = True
        try:
            state = self.all_packets_chk.Get3StateValue()
            if state == wx.CHK_CHECKED:
                for cb in self.packet_checks:
                    cb.SetValue(True)
                msg = "Tüm servis paketleri seçildi."
            elif state == wx.CHK_UNCHECKED:
                for cb in self.packet_checks:
                    cb.SetValue(False)
                msg = "Tüm servis paketleri kaldırıldı."
            else:
                # Kısmi durum seçildiğinde ilk ve son kutuyu işaretleyerek örnekle
                for i, cb in enumerate(self.packet_checks):
                    cb.SetValue(i in (0, len(self.packet_checks) - 1))
                msg = "Servis paketleri kısmi (2/4) olarak seçildi."
            self.frame.announce(msg)
        finally:
            self._syncing_packets = False

    def _on_child_packet_toggle(self, _event: wx.CommandEvent) -> None:
        if self._syncing_packets:
            return
        self._refresh_master_packet_state()

    def _on_spice_slide(self, _event: wx.CommandEvent) -> None:
        val = self.spice_slider.GetValue()
        desc = SPICE_LABELS.get(val, str(val))
        text = f"Acılık Derecesi: {val} — {desc} (0-10)"
        self.spice_label.SetLabel(text)
        self.frame.announce(f"Acılık {val}: {desc}")

    def _on_bake_slide(self, _event: wx.CommandEvent) -> None:
        val = self.bake_slider.GetValue()
        desc = BAKE_LABELS.get(val, str(val))
        text = f"Pişme Derecesi: {val} — {desc} (1-5)"
        self.bake_label.SetLabel(text)
        self.frame.announce(f"Pişme düzeyi {val}: {desc}")

    def _on_express_toggle(self, _event: wx.CommandEvent) -> None:
        active = self.express_toggle.GetValue()
        state_txt = "Açık" if active else "Kapalı"
        self.express_toggle.SetLabel(
            f"Ekspres &Fırın (+{format_tl(EXPRESS_BAKE_PRICE)}) [{state_txt}]"
        )
        self._update_price_preview()
        self.frame.announce(
            f"Ekspres fırın {state_txt.lower()}. "
            f"Güncel pizza tutarı: {self.preview_price_txt.GetValue()}"
        )

    def _update_price_preview(self) -> None:
        unit = calculate_custom_pizza_price(
            size_index=self.size_radiobox.GetSelection(),
            dough_index=self._get_selected_dough_index(),
            sauce_index=self.sauce_choice.GetSelection(),
            topping_indices=list(self.toppings_clb.GetCheckedItems()),
            extra_cheese=self.extra_cheese_chk.GetValue(),
            stuffed_crust=self.stuffed_crust_chk.GetValue(),
            express_bake=self.express_toggle.GetValue(),
        )
        qty = self.qty_spin.GetValue()
        total = round(unit * qty, 2)
        self.preview_price_txt.SetValue(
            f"Birim: {format_tl(unit)} | {qty} Adet Toplam: {format_tl(total)}"
        )

    def _on_add_to_cart(self, _event: wx.CommandEvent) -> None:
        size_idx = self.size_radiobox.GetSelection()
        dough_idx = self._get_selected_dough_index()
        sauce_idx = self.sauce_choice.GetSelection()
        topping_indices = list(self.toppings_clb.GetCheckedItems())
        extra_cheese = self.extra_cheese_chk.GetValue()
        stuffed_crust = self.stuffed_crust_chk.GetValue()
        express = self.express_toggle.GetValue()
        qty = self.qty_spin.GetValue()

        unit = calculate_custom_pizza_price(
            size_idx,
            dough_idx,
            sauce_idx,
            topping_indices,
            extra_cheese,
            stuffed_crust,
            express,
        )

        size_name = PIZZA_SIZES[size_idx][0].split(" (")[0]
        dough_name = DOUGH_TYPES[dough_idx][0]
        sauce_name = SAUCE_TYPES[sauce_idx][0]
        toppings = [TOPPINGS[i][0] for i in topping_indices]
        packets = [cb.GetLabel() for cb in self.packet_checks if cb.GetValue()]

        detail_parts = [
            dough_name,
            sauce_name,
            f"Acı: {self.spice_slider.GetValue()}/10",
            f"Pişme: {BAKE_LABELS[self.bake_slider.GetValue()]}",
        ]
        if toppings:
            detail_parts.append("Malzemeler: " + ", ".join(toppings))
        if extra_cheese:
            detail_parts.append("Ekstra Mozzarella")
        if stuffed_crust:
            detail_parts.append("Peynir Dolgulu Kenar")
        if self.oregano_chk.GetValue():
            detail_parts.append("Kekikli")
        if express:
            detail_parts.append("Ekspres Fırın")
        if packets:
            detail_parts.append("Paketler: " + ", ".join(packets))

        item = OrderItem(
            name=f"Özel Pizza ({size_name})",
            details="; ".join(detail_parts),
            quantity=qty,
            unit_price=unit,
        )
        self.frame.add_item_to_cart(item)

    def reset_defaults(self) -> None:
        self.size_radiobox.SetSelection(1)
        self.dough_radios[1].SetValue(True)
        self.sauce_choice.SetSelection(0)
        self.extra_cheese_chk.SetValue(False)
        self.stuffed_crust_chk.SetValue(False)
        self.oregano_chk.SetValue(True)
        for i in range(self.toppings_clb.GetCount()):
            self.toppings_clb.Check(i, False)
        self.spice_slider.SetValue(2)
        self.spice_label.SetLabel("Acılık Derecesi: 2 — Hafif Acı (0-10)")
        self.bake_slider.SetValue(3)
        self.bake_label.SetLabel("Pişme Derecesi: 3 — Standart Pişmiş (1-5)")
        self.qty_spin.SetValue(1)
        self.express_toggle.SetValue(False)
        self.express_toggle.SetLabel(
            f"Ekspres &Fırın (+{format_tl(EXPRESS_BAKE_PRICE)}) [Kapalı]"
        )
        for i, cb in enumerate(self.packet_checks):
            cb.SetValue(i in (0, 3))
        self._refresh_master_packet_state()
        self._update_price_preview()

    def get_control_map(self) -> dict[str, wx.Window]:
        return {"add_pizza_btn": self.add_pizza_btn}


class CatalogTab(wx.Panel):
    """
    Sekme 3: Menü Ağacı & Yan Ürünler.
    Bileşenler: SearchCtrl, SplitterWindow, TreeCtrl + PopupMenu,
    ListBox (LB_EXTENDED çoklu seçim), HyperlinkCtrl, TextCtrl (salt okunur).
    """

    def __init__(self, parent: wx.Window, frame: "PizzaOrderFrame") -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self.frame = frame
        self._tree_item_data: dict[wx.TreeItemId, Optional[tuple[str, float, str]]] = {}
        self._filtered_sides: list[tuple[str, float]] = list(SIDE_ITEMS)
        self._build_ui()

    def _build_ui(self) -> None:
        root = wx.BoxSizer(wx.VERTICAL)

        # --- Arama Çubuğu (SearchCtrl) ---
        search_row = wx.BoxSizer(wx.HORIZONTAL)
        lbl_search = wx.StaticText(self, label="Menüde &Ara:")
        self.search_ctrl = wx.SearchCtrl(self, style=wx.TE_PROCESS_ENTER)
        self.search_ctrl.ShowSearchButton(True)
        self.search_ctrl.ShowCancelButton(True)
        self.search_ctrl.SetDescriptiveText("Pizza, tatlı veya içecek ara...")
        self.search_ctrl.SetName("Menüde Ara (Arama Kutusu)")
        search_row.Add(lbl_search, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        search_row.Add(self.search_ctrl, 1, wx.EXPAND)
        root.Add(search_row, 0, wx.ALL | wx.EXPAND, 8)

        # --- Bölünmüş Pencere (SplitterWindow) ---
        self.splitter = wx.SplitterWindow(
            self, style=wx.SP_LIVE_UPDATE | wx.SP_3D
        )
        self.splitter.SetMinimumPaneSize(220)
        self.splitter.SetName("Menü Ağacı ve Yan Ürünler Bölünmüş Penceresi")

        # Sol Panel: Menü Ağacı (TreeCtrl)
        left_panel = wx.Panel(self.splitter)
        left_sizer = wx.BoxSizer(wx.VERTICAL)
        lbl_tree = wx.StaticText(
            left_panel,
            label="Me&nü Ağacı (Sağ/Sol Ok ile açıp kapatın, Enter veya Shift+F10):",
        )
        self.menu_tree = wx.TreeCtrl(
            left_panel,
            style=wx.TR_HAS_BUTTONS | wx.TR_LINES_AT_ROOT | wx.TR_DEFAULT_STYLE,
        )
        self.menu_tree.SetName("Kategorili Menü Ağacı (Ağaç Görünümü)")
        self.add_tree_btn = wx.Button(left_panel, label="Ağaçtan Seçili Ürünü &Ekle")
        self.add_tree_btn.SetName("Ağaçtan Seçili Ürünü Sepete Ekle")
        left_sizer.Add(lbl_tree, 0, wx.ALL, 4)
        left_sizer.Add(self.menu_tree, 1, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 4)
        left_sizer.Add(self.add_tree_btn, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 4)
        left_panel.SetSizer(left_sizer)

        # Sağ Panel: Ürün Açıklaması + Çoklu Seçim İçecek/Yan Ürün Listesi + Köprü
        right_panel = wx.Panel(self.splitter)
        right_sizer = wx.BoxSizer(wx.VERTICAL)

        lbl_detail = wx.StaticText(right_panel, label="Seçili Menü Öğesi Açıklaması:")
        self.detail_txt = wx.TextCtrl(
            right_panel,
            value="Ağaç görünümünden bir ürün seçtiğinizde ayrıntısı burada görünür.",
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP,
            size=(-1, 70),
        )
        self.detail_txt.SetName("Seçili Menü Öğesi Açıklaması")
        right_sizer.Add(lbl_detail, 0, wx.ALL, 4)
        right_sizer.Add(self.detail_txt, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 4)

        lbl_sides = wx.StaticText(
            right_panel,
            label="&İçecekler ve Yan Ürünler (Çoklu Seçim: Shift+Ok / Ctrl+Space):",
        )
        self.sides_listbox = wx.ListBox(
            right_panel,
            style=wx.LB_EXTENDED,
        )
        self.sides_listbox.SetName("İçecekler ve Yan Ürünler Çoklu Seçim Listesi")
        right_sizer.Add(lbl_sides, 0, wx.ALL, 4)
        right_sizer.Add(self.sides_listbox, 1, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 4)

        self.add_sides_btn = wx.Button(
            right_panel, label="Seçili Yan &Ürünleri Sepete Ekle"
        )
        self.add_sides_btn.SetName("Seçili Yan Ürünleri Sepete Ekle")
        right_sizer.Add(self.add_sides_btn, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 4)

        self.allergen_link = wx.adv.HyperlinkCtrl(
            right_panel,
            label="Alerjen ve Besin Değerleri Bilgilendirmesini Oku",
            url="https://ornek.local/alerjenler",
        )
        self.allergen_link.SetName("Alerjen ve Besin Değerleri Bağlantısı")
        right_sizer.Add(self.allergen_link, 0, wx.ALL, 6)

        right_panel.SetSizer(right_sizer)
        self.splitter.SplitVertically(left_panel, right_panel, 340)
        root.Add(self.splitter, 1, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        self.SetSizer(root)
        self._populate_catalog("")
        self._bind_events()
        self._register_help()

    def _populate_catalog(self, query: str) -> tuple[int, int]:
        q = query.strip().lower()
        self.menu_tree.DeleteAllItems()
        self._tree_item_data.clear()

        root_id = self.menu_tree.AddRoot("Pizza Dükkanı Menüsü")
        self._tree_item_data[root_id] = None
        tree_matches = 0

        for cat_name, items in CATALOG_TREE.items():
            matched = [
                it
                for it in items
                if not q
                or q in it[0].lower()
                or q in it[2].lower()
                or q in cat_name.lower()
            ]
            if matched:
                cat_id = self.menu_tree.AppendItem(root_id, f"{cat_name} ({len(matched)})")
                self._tree_item_data[cat_id] = None
                for name, price, desc in matched:
                    leaf_id = self.menu_tree.AppendItem(
                        cat_id, f"{name} — {format_tl(price)}"
                    )
                    self._tree_item_data[leaf_id] = (name, price, desc)
                    tree_matches += 1
                self.menu_tree.Expand(cat_id)
        self.menu_tree.Expand(root_id)

        self._filtered_sides = [
            it for it in SIDE_ITEMS if not q or q in it[0].lower()
        ]
        self.sides_listbox.Set(
            [f"{name} — {format_tl(price)}" for name, price in self._filtered_sides]
        )
        return tree_matches, len(self._filtered_sides)

    def _bind_events(self) -> None:
        self.search_ctrl.Bind(wx.EVT_TEXT, self._on_search_change)
        self.search_ctrl.Bind(wx.EVT_SEARCHCTRL_SEARCH_BTN, self._on_search_submit)
        self.search_ctrl.Bind(wx.EVT_SEARCHCTRL_CANCEL_BTN, self._on_search_cancel)
        self.search_ctrl.Bind(wx.EVT_TEXT_ENTER, self._on_search_submit)

        self.menu_tree.Bind(wx.EVT_TREE_SEL_CHANGED, self._on_tree_select)
        self.menu_tree.Bind(wx.EVT_TREE_ITEM_ACTIVATED, self._on_tree_activate)
        self.menu_tree.Bind(wx.EVT_CONTEXT_MENU, self._on_tree_context_menu)
        self.add_tree_btn.Bind(wx.EVT_BUTTON, lambda _e: self._add_selected_tree_item())

        self.add_sides_btn.Bind(wx.EVT_BUTTON, self._on_add_selected_sides)
        self.sides_listbox.Bind(wx.EVT_LISTBOX_DCLICK, self._on_add_selected_sides)
        self.allergen_link.Bind(wx.adv.EVT_HYPERLINK, self._on_allergen_link)

    def _register_help(self) -> None:
        reg = self.frame.help_registry
        reg.register(
            self.search_ctrl,
            "Menüde Ara",
            "Arama Kutusu (SearchCtrl)",
            "Yazdıkça Menü Ağacı ve Yan Ürünler canlı filtrelenir; Enter sonuç sayısını bildirir.",
            "Arama metnini yazın. Enter sonuç sayısını anons eder; İptal düğmesi veya metni silmek tüm listeyi geri getirir.",
            "İçinde arama ve temizleme düğmesi bulunan yerel arama kutusunu öğretir.",
        )
        reg.register(
            self.menu_tree,
            "Kategorili Menü Ağacı",
            "Ağaç Görünümü (TreeCtrl)",
            "Yukarı/Aşağı Ok ile gezin, Sağ Ok ile dalı açın, Sol Ok ile kapatın, Enter ile ekleyin.",
            "Sağ Ok kapalı kategoriyi açar veya alt öğeye iner; Sol Ok dalı kapatır veya üst kategoriye çıkar. Enter ürünü sepete ekler, Shift+F10 bağlam menüsünü açar.",
            "Windows Gezgini klasör yapısına benzer hiyerarşik TreeView kontrolünü öğretir.",
        )
        reg.register(
            self.add_tree_btn,
            "Ağaçtan Seçili Ürünü Ekle",
            "Standart Düğme (Button)",
            "Menü ağacında seçili ürünü 1 adet olarak sepete ekler.",
            "Space veya Enter ile etkinleştirin.",
            "Ağaçta seçili hazır pizzayı veya tatlıyı sepete gönderir.",
        )
        reg.register(
            self.detail_txt,
            "Seçili Menü Öğesi Açıklaması",
            "Salt Okunur Çok Satırlı Metin (TextCtrl TE_READONLY)",
            "Ağaçta seçilen ürünün içeriğini ve fiyatını gösterir.",
            "Yukarı/Aşağı Ok ile açıklamayı satır satır okuyabilirsiniz.",
            "Seçili ağaç öğesinin ayrıntılarını sunar.",
        )
        reg.register(
            self.sides_listbox,
            "İçecekler ve Yan Ürünler",
            "Çoklu Seçim Liste Kutusu (ListBox LB_EXTENDED)",
            "Shift+Ok ile bitişik, Ctrl+Ok ve Ctrl+Space ile ayrı birden fazla ürün seçin.",
            "Tek seçim için Ok tuşları; bitişik çoklu seçim için Shift+Yukarı/Aşağı Ok; bağımsız çoklu seçim için Ctrl+Ok ile gezip Ctrl+Space ile seçin.",
            "Birden fazla öğenin aynı anda seçilebildiği genişletilmiş ListBox kontrolünü öğretir.",
        )
        reg.register(
            self.add_sides_btn,
            "Seçili Yan Ürünleri Sepete Ekle",
            "Standart Düğme (Button)",
            "Listede seçtiğiniz tüm içecek ve yan ürünleri sepete ekler.",
            "Space veya Enter ile seçili tüm öğeleri sepete aktarın.",
            "Çoklu seçim listesindeki öğeleri tek seferde sepete ekler.",
        )
        reg.register(
            self.allergen_link,
            "Alerjen ve Besin Değerleri Bağlantısı",
            "Köprü / Bağlantı (HyperlinkCtrl)",
            "Enter veya Space ile alerjen bilgilendirme penceresini açar.",
            "Web bağlantısı gibi çalışır; ekran okuyucu tarafından 'bağlantı' (link) olarak anons edilir.",
            "Masaüstü uygulamalarındaki yerel köprü (SysLink / Hyperlink) bileşenini öğretir.",
        )

    def _on_search_change(self, _event: wx.CommandEvent) -> None:
        self._populate_catalog(self.search_ctrl.GetValue())

    def _on_search_submit(self, _event: wx.CommandEvent) -> None:
        t_cnt, s_cnt = self._populate_catalog(self.search_ctrl.GetValue())
        self.frame.announce(
            f"Arama tamamlandı: Menü ağacında {t_cnt} ürün, yan ürünlerde {s_cnt} öğe bulundu."
        )

    def _on_search_cancel(self, _event: wx.CommandEvent) -> None:
        self.search_ctrl.SetValue("")
        t_cnt, s_cnt = self._populate_catalog("")
        self.frame.announce(
            f"Arama temizlendi. Toplam {t_cnt} menü ürünü ve {s_cnt} yan ürün gösteriliyor."
        )

    def _on_tree_select(self, event: wx.TreeEvent) -> None:
        item_id = event.GetItem()
        payload = self._tree_item_data.get(item_id)
        if payload:
            name, price, desc = payload
            self.detail_txt.SetValue(f"{name} ({format_tl(price)})\n{desc}")
        else:
            label = self.menu_tree.GetItemText(item_id) if item_id.IsOk() else ""
            self.detail_txt.SetValue(
                f"Kategori: {label}\nAlt ürünleri görmek için Sağ Ok tuşuna basın."
            )

    def _on_tree_activate(self, _event: wx.TreeEvent) -> None:
        item_id = self.menu_tree.GetSelection()
        if not item_id.IsOk():
            return
        if self._tree_item_data.get(item_id):
            self._add_selected_tree_item()
        else:
            self.menu_tree.Toggle(item_id)

    def _add_selected_tree_item(self) -> None:
        item_id = self.menu_tree.GetSelection()
        if not item_id.IsOk():
            self.frame.announce("Önce menü ağacından bir ürün seçin.")
            return
        payload = self._tree_item_data.get(item_id)
        if not payload:
            self.frame.announce(
                "Bir kategori başlığı seçili. Alt ürünlere geçmek için Sağ veya Aşağı Ok kullanın."
            )
            return
        name, price, desc = payload
        self.frame.add_item_to_cart(
            OrderItem(name=name, details=desc, quantity=1, unit_price=price)
        )

    def _on_tree_context_menu(self, _event: wx.ContextMenuEvent) -> None:
        menu = wx.Menu()
        id_add = wx.NewIdRef()
        id_expand = wx.NewIdRef()
        id_collapse = wx.NewIdRef()

        menu.Append(id_add, "Seçili Ürünü Sepete &Ekle")
        menu.AppendSeparator()
        menu.Append(id_expand, "Tüm Kategorileri &Genişlet")
        menu.Append(id_collapse, "Tüm Kategorileri &Daralt")

        self.Bind(wx.EVT_MENU, lambda _e: self._add_selected_tree_item(), id=id_add)
        self.Bind(wx.EVT_MENU, self._on_expand_all, id=id_expand)
        self.Bind(wx.EVT_MENU, self._on_collapse_all, id=id_collapse)

        self.menu_tree.PopupMenu(menu)
        menu.Destroy()

    def _on_expand_all(self, _event: wx.CommandEvent) -> None:
        self.menu_tree.ExpandAll()
        self.frame.announce("Menü ağacındaki tüm kategoriler genişletildi.")

    def _on_collapse_all(self, _event: wx.CommandEvent) -> None:
        root = self.menu_tree.GetRootItem()
        if root.IsOk():
            child, cookie = self.menu_tree.GetFirstChild(root)
            while child.IsOk():
                self.menu_tree.Collapse(child)
                child, cookie = self.menu_tree.GetNextChild(root, cookie)
        self.frame.announce("Menü ağacındaki tüm kategoriler daraltıldı.")

    def _on_add_selected_sides(self, _event: wx.CommandEvent) -> None:
        selections = self.sides_listbox.GetSelections()
        if not selections:
            self.frame.announce("Lütfen yan ürünler listesinden en az bir ürün seçin.")
            return
        added_names: list[str] = []
        for idx in selections:
            if 0 <= idx < len(self._filtered_sides):
                name, price = self._filtered_sides[idx]
                self.frame.state.add_item(
                    OrderItem(
                        name=name, details="İçecek / Yan Ürün", quantity=1, unit_price=price
                    )
                )
                added_names.append(name)
        self.frame.refresh_cart_and_totals()
        self.frame.announce(
            f"{len(added_names)} yan ürün sepete eklendi ({', '.join(added_names)}). "
            f"Yeni toplam: {format_tl(self.frame.state.grand_total)}"
        )

    def _on_allergen_link(self, _event: wx.adv.HyperlinkEvent) -> None:
        msg = (
            "Alerjen ve Besin Değerleri Özeti:\n\n"
            "- Klasik, İnce ve Kalın hamurlar buğday gluteni içerir.\n"
            "- Glutensiz hamur ayrı tepside pişirilir.\n"
            "- Tüm peynirli pizzalar ve beyaz krema süt ürünü (laktoz) içerir.\n"
            "- Pesto sos çam fıstığı (sert kabuklu yemiş) içerir.\n"
            "- Ton balıklı pizza balık alerjeni içerir.\n\n"
            "Teslimat sekmesindeki 'Alerjen Filtresi Seç' düğmesi ile siparişinize "
            "özel alerjen uyarısı ekleyebilirsiniz."
        )
        with wx.MessageDialog(
            self.frame,
            msg,
            "Alerjen ve Besin Değerleri Bilgilendirmesi",
            wx.OK | wx.ICON_INFORMATION,
        ) as dlg:
            dlg.ShowModal()


class DeliveryTab(wx.ScrolledWindow):
    """
    Sekme 4: Teslimat & Zamanlama.
    Bileşenler: DatePickerCtrl, TimePickerCtrl, CalendarCtrl (çift yönlü senkron),
    SpinCtrlDouble, CheckBox, SingleChoiceDialog, MultiChoiceDialog.
    """

    def __init__(self, parent: wx.Window, frame: "PizzaOrderFrame") -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self.SetScrollRate(0, 12)
        self.frame = frame
        self._syncing_date = False
        self._build_ui()

    def _build_ui(self) -> None:
        root = wx.BoxSizer(wx.VERTICAL)

        # --- Tarih & Saat Grubu ---
        dt_box = wx.StaticBox(self, label="Teslimat Tarihi ve Saati")
        dt_sizer = wx.StaticBoxSizer(dt_box, wx.VERTICAL)

        dt_row = wx.BoxSizer(wx.HORIZONTAL)
        lbl_date = wx.StaticText(self, label="Teslimat &Tarihi (Tarih Seçici):")
        self.date_picker = wx.adv.DatePickerCtrl(
            self, style=wx.adv.DP_DROPDOWN | wx.adv.DP_SHOWCENTURY
        )
        self.date_picker.SetName("Teslimat Tarihi (Tarih Seçici)")

        lbl_time = wx.StaticText(self, label="Teslimat S&aati (Saat Seçici):")
        self.time_picker = wx.adv.TimePickerCtrl(self)
        self.time_picker.SetTime(19, 30, 0)
        self.time_picker.SetName("Teslimat Saati (Saat Seçici)")

        dt_row.Add(lbl_date, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        dt_row.Add(self.date_picker, 1, wx.RIGHT, 16)
        dt_row.Add(lbl_time, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        dt_row.Add(self.time_picker, 1)
        dt_sizer.Add(dt_row, 0, wx.ALL | wx.EXPAND, 8)

        lbl_cal = wx.StaticText(
            self,
            label="Etkileşimli Ta&kvim (Tarih Seçici ile senkronize; Ok tuşları ve PageUp/PageDown):",
        )
        self.calendar = wx.adv.CalendarCtrl(
            self,
            style=wx.adv.CAL_SHOW_HOLIDAYS | wx.adv.CAL_MONDAY_FIRST,
        )
        self.calendar.SetName("Teslimat Takvimi (Takvim Kontrolü)")
        dt_sizer.Add(lbl_cal, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        dt_sizer.Add(self.calendar, 0, wx.ALL, 8)
        root.Add(dt_sizer, 0, wx.ALL | wx.EXPAND, 8)

        # --- Teslimat Tercihleri, Bahşiş (SpinCtrlDouble) ve Diyaloglar ---
        opt_box = wx.StaticBox(self, label="Teslimat Tercihleri, Bahşiş ve Şube")
        opt_sizer = wx.StaticBoxSizer(opt_box, wx.VERTICAL)

        self.contactless_chk = wx.CheckBox(
            self, label="Te&massız Teslimat (Zili çal, siparişi kapıya bırak)"
        )
        self.contactless_chk.SetValue(True)
        self.contactless_chk.SetName("Temassız Teslimat")
        opt_sizer.Add(self.contactless_chk, 0, wx.ALL, 6)

        tip_row = wx.BoxSizer(wx.HORIZONTAL)
        lbl_tip = wx.StaticText(self, label="Kurye &Bahşişi (TL — Ondalıklı Döndürücü):")
        self.tip_spin = wx.SpinCtrlDouble(
            self, min=0.0, max=500.0, initial=0.0, inc=5.0
        )
        self.tip_spin.SetDigits(2)
        self.tip_spin.SetName("Kurye Bahşişi TL (Ondalıklı Sayısal Döndürücü)")
        tip_row.Add(lbl_tip, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 8)
        tip_row.Add(self.tip_spin, 0)
        opt_sizer.Add(tip_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        branch_row = wx.BoxSizer(wx.HORIZONTAL)
        self.branch_btn = wx.Button(self, label="&Şube Seç (Tekli Seçim Diyaloğu)...")
        self.branch_btn.SetName("Şube Seç (Tekli Seçim Diyaloğu)")
        self.branch_txt = wx.TextCtrl(
            self, value=self.frame.state.branch, style=wx.TE_READONLY
        )
        self.branch_txt.SetName("Seçili Şube")
        branch_row.Add(self.branch_btn, 0, wx.RIGHT, 8)
        branch_row.Add(self.branch_txt, 1, wx.EXPAND)
        opt_sizer.Add(branch_row, 0, wx.ALL | wx.EXPAND, 6)

        allergen_row = wx.BoxSizer(wx.HORIZONTAL)
        self.allergen_btn = wx.Button(
            self, label="A&lerjen Filtresi Seç (Çoklu Seçim Diyaloğu)..."
        )
        self.allergen_btn.SetName("Alerjen Filtresi Seç (Çoklu Seçim Diyaloğu)")
        self.allergen_txt = wx.TextCtrl(
            self, value="Seçili alerjen kısıtlaması yok", style=wx.TE_READONLY
        )
        self.allergen_txt.SetName("Seçili Alerjen Kısıtlamaları")
        allergen_row.Add(self.allergen_btn, 0, wx.RIGHT, 8)
        allergen_row.Add(self.allergen_txt, 1, wx.EXPAND)
        opt_sizer.Add(allergen_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 6)

        root.Add(opt_sizer, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)
        self.SetSizer(root)
        self._bind_events()
        self._register_help()

    def _bind_events(self) -> None:
        self.date_picker.Bind(wx.adv.EVT_DATE_CHANGED, self._on_date_picker_change)
        self.calendar.Bind(wx.adv.EVT_CALENDAR_SEL_CHANGED, self._on_calendar_change)
        self.time_picker.Bind(wx.adv.EVT_TIME_CHANGED, self._on_time_change)
        self.contactless_chk.Bind(wx.EVT_CHECKBOX, self._on_option_change)
        self.tip_spin.Bind(wx.EVT_SPINCTRLDOUBLE, self._on_tip_change)
        self.branch_btn.Bind(wx.EVT_BUTTON, self._on_choose_branch)
        self.allergen_btn.Bind(wx.EVT_BUTTON, self._on_choose_allergens)

    def _register_help(self) -> None:
        reg = self.frame.help_registry
        reg.register(
            self.date_picker,
            "Teslimat Tarihi",
            "Tarih Seçici (DatePickerCtrl)",
            "Sol/Sağ Ok ile gün-ay-yıl arasında geçin, Yukarı/Aşağı Ok ile değiştirin.",
            "Gün, ay ve yıl bölümleri arasında Sol/Sağ Ok ile geçilir; değer Yukarı/Aşağı Ok veya rakam tuşlarıyla değiştirilir. Alt+Aşağı Ok takvim açar.",
            "Windows yerel Tarih Seçici (SysDateTimePick32) kontrolünü öğretir.",
        )
        reg.register(
            self.time_picker,
            "Teslimat Saati",
            "Saat Seçici (TimePickerCtrl)",
            "Sol/Sağ Ok ile saat ve dakika arasında geçip Yukarı/Aşağı Ok ile ayarlayın.",
            "Saat, dakika ve saniye alanları arasında Sol/Sağ Ok ile geçin; değerleri Yukarı/Aşağı Ok veya rakamlarla girin.",
            "Windows yerel Saat Seçici kontrolünü öğretir.",
        )
        reg.register(
            self.calendar,
            "Teslimat Takvimi",
            "Takvim Kontrolü (CalendarCtrl)",
            "Ok tuşlarıyla günleri, PageUp/PageDown ile ayları değiştirin.",
            "Sol/Sağ Ok önceki/sonraki gün, Yukarı/Aşağı Ok önceki/sonraki hafta, PageUp/PageDown önceki/sonraki ay seçer. Yukarıdaki Tarih Seçici ile senkron çalışır.",
            "Etkileşimli aylık takvim (MonthCalendar) bileşenini öğretir.",
        )
        reg.register(
            self.contactless_chk,
            "Temassız Teslimat",
            "Onay Kutusu (CheckBox)",
            "Space ile temassız teslimat tercihini açıp kapatın.",
            "Space tuşu seçimi değiştirir.",
            "Siparişin kapıya bırakılmasını belirler.",
        )
        reg.register(
            self.tip_spin,
            "Kurye Bahşişi",
            "Ondalıklı Sayı Döndürücü (SpinCtrlDouble)",
            "Yukarı/Aşağı Ok ile 5,00 TL adımlarla artırıp azaltın veya sayı yazın.",
            "Yukarı/Aşağı Ok 5,00 TL adım atar; doğrudan ondalıklı tutar da yazabilirsiniz.",
            "Ondalıklı para/ölçü değerleri için SpinCtrlDouble bileşenini öğretir.",
        )
        reg.register(
            self.branch_btn,
            "Şube Seç",
            "Düğme + Tekli Seçim Diyaloğu (Button + SingleChoiceDialog)",
            "Space/Enter ile tekli seçim diyalog penceresini açar.",
            "Açılan pencerede Yukarı/Aşağı Ok ile şube seçip Enter ile onaylayın.",
            "İşletim sisteminin standart tekli seçim diyaloğunu (SingleChoiceDialog) öğretir.",
        )
        reg.register(
            self.branch_txt,
            "Seçili Şube",
            "Salt Okunur Metin Kutusu (TextCtrl TE_READONLY)",
            "Siparişi hazırlayacak seçili şubeyi gösterir.",
            "Salt okunur; ok tuşlarıyla okuyabilirsiniz.",
            "SingleChoiceDialog sonucunu gösterir.",
        )
        reg.register(
            self.allergen_btn,
            "Alerjen Filtresi Seç",
            "Düğme + Çoklu Seçim Diyaloğu (Button + MultiChoiceDialog)",
            "Space/Enter ile çoklu seçim diyalog penceresini açar.",
            "Açılan listede Ok tuşlarıyla gezip Space ile birden fazla alerjen işaretleyip Enter ile onaylayın.",
            "İşletim sisteminin standart çoklu seçim diyaloğunu (MultiChoiceDialog) öğretir.",
        )
        reg.register(
            self.allergen_txt,
            "Seçili Alerjen Kısıtlamaları",
            "Salt Okunur Metin Kutusu (TextCtrl TE_READONLY)",
            "Seçtiğiniz alerjen uyarılarını listeler.",
            "Salt okunur; ok tuşlarıyla inceleyebilirsiniz.",
            "MultiChoiceDialog sonucunu gösterir.",
        )

    @staticmethod
    def _wx_date_to_iso(dt: wx.DateTime) -> str:
        return f"{dt.GetYear():04d}-{dt.GetMonth() + 1:02d}-{dt.GetDay():02d}"

    @staticmethod
    def _iso_to_wx_date(iso_str: str) -> wx.DateTime:
        try:
            d = datetime.date.fromisoformat(iso_str)
            return wx.DateTime.FromDMY(d.day, d.month - 1, d.year)
        except Exception:
            return wx.DateTime.Now()

    def _on_date_picker_change(self, _event: wx.adv.DateEvent) -> None:
        if self._syncing_date:
            return
        self._syncing_date = True
        try:
            dt = self.date_picker.GetValue()
            self.calendar.SetDate(dt)
            self.frame.state.delivery_date = self._wx_date_to_iso(dt)
            self.frame.refresh_summary_and_progress()
        finally:
            self._syncing_date = False

    def _on_calendar_change(self, _event: wx.adv.CalendarEvent) -> None:
        if self._syncing_date:
            return
        self._syncing_date = True
        try:
            dt = self.calendar.GetDate()
            self.date_picker.SetValue(dt)
            self.frame.state.delivery_date = self._wx_date_to_iso(dt)
            self.frame.refresh_summary_and_progress()
            self.frame.announce(f"Teslimat tarihi: {self.frame.state.delivery_date}")
        finally:
            self._syncing_date = False

    def _on_time_change(self, _event: wx.adv.DateEvent) -> None:
        t = self.time_picker.GetValue()
        self.frame.state.delivery_time = f"{t.GetHour():02d}:{t.GetMinute():02d}"
        self.frame.refresh_summary_and_progress()

    def _on_option_change(self, _event: wx.CommandEvent) -> None:
        self.frame.state.contactless = self.contactless_chk.GetValue()
        self.frame.refresh_summary_and_progress()

    def _on_tip_change(self, _event: wx.SpinDoubleEvent) -> None:
        self.frame.state.tip_amount = round(float(self.tip_spin.GetValue()), 2)
        self.frame.refresh_cart_and_totals()

    def _on_choose_branch(self, _event: wx.CommandEvent) -> None:
        self.frame.open_branch_dialog()

    def _on_choose_allergens(self, _event: wx.CommandEvent) -> None:
        self.frame.open_allergen_dialog()

    def load_from_state(self) -> None:
        s = self.frame.state
        self._syncing_date = True
        try:
            dt = self._iso_to_wx_date(s.delivery_date)
            self.date_picker.SetValue(dt)
            self.calendar.SetDate(dt)
        finally:
            self._syncing_date = False

        try:
            hh, mm = [int(p) for p in s.delivery_time.split(":")[:2]]
            self.time_picker.SetTime(hh, mm, 0)
        except Exception:
            self.time_picker.SetTime(19, 30, 0)

        self.contactless_chk.SetValue(s.contactless)
        self.tip_spin.SetValue(s.tip_amount)
        self.branch_txt.SetValue(s.branch)
        self.allergen_txt.SetValue(
            ", ".join(s.excluded_allergens)
            if s.excluded_allergens
            else "Seçili alerjen kısıtlaması yok"
        )


class CartPaymentTab(wx.ScrolledWindow):
    """
    Sekme 5: Sepet & Ödeme.
    Bileşenler: ListCtrl (LC_REPORT) + PopupMenu, Button + TextEntryDialog,
    RadioBox, TextCtrl (şartlı + salt okunur fiş), Gauge, ProgressDialog,
    FileDialog, MessageDialog.
    """

    def __init__(self, parent: wx.Window, frame: "PizzaOrderFrame") -> None:
        super().__init__(parent, style=wx.TAB_TRAVERSAL)
        self.SetScrollRate(0, 12)
        self.frame = frame
        self._build_ui()

    def _build_ui(self) -> None:
        root = wx.BoxSizer(wx.VERTICAL)

        # --- Sepet Tablosu (ListCtrl LC_REPORT) ---
        cart_box = wx.StaticBox(self, label="Sepet Tablosu (Çok Sütunlu Liste)")
        cart_sizer = wx.StaticBoxSizer(cart_box, wx.VERTICAL)

        lbl_cart = wx.StaticText(
            self,
            label="Sepetteki &Ürünler (Ok tuşları: gezin, +/-: adet, Delete: sil, Shift+F10: bağlam menüsü):",
        )
        self.cart_list = wx.ListCtrl(
            self,
            style=wx.LC_REPORT | wx.LC_SINGLE_SEL | wx.BORDER_SUNKEN,
            size=(-1, 150),
        )
        self.cart_list.SetName("Sepet Tablosu (Çok Sütunlu Liste)")
        self.cart_list.InsertColumn(0, "Ürün", width=180)
        self.cart_list.InsertColumn(1, "Özellikler", width=260)
        self.cart_list.InsertColumn(2, "Adet", wx.LIST_FORMAT_RIGHT, width=55)
        self.cart_list.InsertColumn(3, "Birim Fiyat", wx.LIST_FORMAT_RIGHT, width=95)
        self.cart_list.InsertColumn(4, "Ara Toplam", wx.LIST_FORMAT_RIGHT, width=105)

        cart_sizer.Add(lbl_cart, 0, wx.ALL, 4)
        cart_sizer.Add(self.cart_list, 1, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 6)

        cart_btn_row = wx.BoxSizer(wx.HORIZONTAL)
        self.inc_btn = wx.Button(self, label="Adet &Artır (+)")
        self.inc_btn.SetName("Seçili Ürünün Adedini Artır")
        self.dec_btn = wx.Button(self, label="Adet A&zalt (-)")
        self.dec_btn.SetName("Seçili Ürünün Adedini Azalt")
        self.del_btn = wx.Button(self, label="Seçili Ürünü S&il (Del)")
        self.del_btn.SetName("Seçili Ürünü Sepetten Sil")
        self.coupon_btn = wx.Button(self, label="İndirim K&uponu Gir (Ctrl+K)...")
        self.coupon_btn.SetName("İndirim Kuponu Kodu Gir (Metin Giriş Diyaloğu)")

        cart_btn_row.Add(self.inc_btn, 0, wx.RIGHT, 6)
        cart_btn_row.Add(self.dec_btn, 0, wx.RIGHT, 6)
        cart_btn_row.Add(self.del_btn, 0, wx.RIGHT, 14)
        cart_btn_row.Add(self.coupon_btn, 0)
        cart_sizer.Add(cart_btn_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        root.Add(cart_sizer, 0, wx.ALL | wx.EXPAND, 8)

        # --- Ödeme Yöntemi + İlerleme Çubuğu (Gauge) ---
        pay_row = wx.BoxSizer(wx.HORIZONTAL)

        self.payment_radio = wx.RadioBox(
            self,
            label="&Ödeme Yöntemi",
            choices=PAYMENT_METHODS,
            majorDimension=2,
            style=wx.RA_SPECIFY_COLS,
        )
        self.payment_radio.SetName("Ödeme Yöntemi Radyo Grubu")
        pay_row.Add(self.payment_radio, 1, wx.RIGHT | wx.EXPAND, 8)

        right_pay = wx.BoxSizer(wx.VERTICAL)
        card_row = wx.BoxSizer(wx.HORIZONTAL)
        lbl_card = wx.StaticText(self, label="Kart Son 4 Hane (Online):")
        self.card_last4_ctrl = wx.TextCtrl(self, size=(90, -1))
        self.card_last4_ctrl.SetMaxLength(4)
        self.card_last4_ctrl.SetName("Online Ödeme Kart Son 4 Hanesi")
        self.card_last4_ctrl.Enable(False)
        card_row.Add(lbl_card, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
        card_row.Add(self.card_last4_ctrl, 0)
        right_pay.Add(card_row, 0, wx.BOTTOM, 8)

        self.progress_label = wx.StaticText(self, label="Form Tamamlanma Oranı: %0")
        self.progress_gauge = wx.Gauge(self, range=100, size=(-1, 22))
        self.progress_gauge.SetName("Sipariş Formu Tamamlanma İlerleme Çubuğu")
        right_pay.Add(self.progress_label, 0, wx.BOTTOM, 4)
        right_pay.Add(self.progress_gauge, 0, wx.EXPAND)
        pay_row.Add(right_pay, 1, wx.EXPAND)
        root.Add(pay_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        # --- Canlı Sipariş Fişi Önizlemesi ---
        receipt_box = wx.StaticBox(self, label="Canlı Sipariş Özeti / Fiş Önizlemesi")
        receipt_sizer = wx.StaticBoxSizer(receipt_box, wx.VERTICAL)
        self.receipt_txt = wx.TextCtrl(
            self,
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_WORDWRAP,
            size=(-1, 145),
        )
        self.receipt_txt.SetName("Canlı Sipariş Özeti ve Fiş Önizlemesi")
        receipt_sizer.Add(self.receipt_txt, 1, wx.ALL | wx.EXPAND, 6)
        root.Add(receipt_sizer, 1, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        # --- Ana İşlem Düğmeleri ---
        bottom_btns = wx.BoxSizer(wx.HORIZONTAL)
        self.save_btn = wx.Button(self, label="Fişi &Kaydet (Ctrl+S)...")
        self.save_btn.SetName("Sipariş Fişini Dosyaya Kaydet")
        self.load_btn = wx.Button(self, label="Sipariş Yük&le (Ctrl+O)...")
        self.load_btn.SetName("Kayıtlı Sipariş Dosyası Yükle")
        self.reset_btn = wx.Button(self, label="Formu Sı&fırla")
        self.reset_btn.SetName("Formu Sıfırla")
        self.submit_btn = wx.Button(self, label="Siparişi Gö&nder (Ctrl+Enter)")
        self.submit_btn.SetName("Siparişi Doğrula ve Gönder")
        self.submit_btn.SetDefault()

        bottom_btns.Add(self.save_btn, 0, wx.RIGHT, 6)
        bottom_btns.Add(self.load_btn, 0, wx.RIGHT, 6)
        bottom_btns.Add(self.reset_btn, 0, wx.RIGHT, 12)
        bottom_btns.AddStretchSpacer(1)
        bottom_btns.Add(self.submit_btn, 0)
        root.Add(bottom_btns, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM | wx.EXPAND, 8)

        self.SetSizer(root)
        self._bind_events()
        self._register_help()

    def _bind_events(self) -> None:
        self.cart_list.Bind(wx.EVT_KEY_DOWN, self._on_cart_key)
        self.cart_list.Bind(wx.EVT_CONTEXT_MENU, self._on_cart_context_menu)
        self.inc_btn.Bind(wx.EVT_BUTTON, lambda _e: self._adjust_selected_qty(+1))
        self.dec_btn.Bind(wx.EVT_BUTTON, lambda _e: self._adjust_selected_qty(-1))
        self.del_btn.Bind(wx.EVT_BUTTON, lambda _e: self._delete_selected_item())
        self.coupon_btn.Bind(wx.EVT_BUTTON, lambda _e: self.frame.open_coupon_dialog())

        self.payment_radio.Bind(wx.EVT_RADIOBOX, self._on_payment_change)
        self.card_last4_ctrl.Bind(wx.EVT_TEXT, self._on_card_change)

        self.save_btn.Bind(wx.EVT_BUTTON, lambda _e: self.frame.on_save_order(None))
        self.load_btn.Bind(wx.EVT_BUTTON, lambda _e: self.frame.on_load_order(None))
        self.reset_btn.Bind(wx.EVT_BUTTON, lambda _e: self.frame.on_new_order(None))
        self.submit_btn.Bind(wx.EVT_BUTTON, lambda _e: self.frame.on_submit_order(None))

    def _register_help(self) -> None:
        reg = self.frame.help_registry
        reg.register(
            self.cart_list,
            "Sepet Tablosu",
            "Çok Sütunlu Liste Görünümü (ListCtrl LC_REPORT)",
            "Yukarı/Aşağı Ok ile ürün seçin; + / - adet değiştirir, Delete siler, Shift+F10 bağlam menüsü açar.",
            "Windows'un standart ayrıntılı liste görünümüdür (SysListView32). Satırlar arasında Yukarı/Aşağı Ok ile gezilir; ekran okuyucular sütun başlıklarını ve değerlerini okur.",
            "Sepetteki ürünleri sütunlu tablo halinde gösteren yerel ListView bileşenini öğretir.",
        )
        reg.register(
            self.inc_btn,
            "Adet Artır",
            "Standart Düğme (Button)",
            "Sepette seçili ürünün adedini 1 artırır.",
            "Space veya Enter ile çalıştırın.",
            "Seçili sepet satırının miktarını artırır.",
        )
        reg.register(
            self.dec_btn,
            "Adet Azalt",
            "Standart Düğme (Button)",
            "Sepette seçili ürünün adedini 1 azaltır (0 olursa siler).",
            "Space veya Enter ile çalıştırın.",
            "Seçili sepet satırının miktarını azaltır.",
        )
        reg.register(
            self.del_btn,
            "Seçili Ürünü Sil",
            "Standart Düğme (Button)",
            "Sepette seçili ürünü kaldırır.",
            "Space veya Enter ile çalıştırın; tablo içindeyken Delete tuşu da aynı işi yapar.",
            "Seçili satırı sepetten çıkarır.",
        )
        reg.register(
            self.coupon_btn,
            "İndirim Kuponu Gir",
            "Düğme + Metin Giriş Diyaloğu (Button + TextEntryDialog)",
            "Standart metin giriş kutusu açar. Örnek kuponlar: PIZZA10, ERISIM20, HOSGELDIN.",
            "Açılan kutuya kupon kodunu yazıp Enter ile onaylayın, Escape ile iptal edin.",
            "İşletim sisteminin standart tek satırlı metin giriş diyaloğunu (TextEntryDialog) öğretir.",
        )
        reg.register(
            self.payment_radio,
            "Ödeme Yöntemi",
            "Radyo Grubu (RadioBox)",
            "Ok tuşlarıyla ödeme yöntemini seçin; Online Kart seçilirse Kart Son 4 Hane alanı açılır.",
            "Yukarı/Aşağı/Sol/Sağ Ok tuşlarıyla ödeme yöntemini değiştirin.",
            "Ödeme yöntemini seçmenizi ve koşullu alan davranışını deneyimlemenizi sağlar.",
        )
        reg.register(
            self.card_last4_ctrl,
            "Kart Son 4 Hanesi",
            "Koşullu Metin Kutusu (TextCtrl)",
            "Online Kart seçildiğinde etkinleşir; en fazla 4 rakam alır.",
            "4 rakam girin (ör. 4242).",
            "Maksimum karakter sınırlamalı (MaxLength=4) koşullu metin alanını öğretir.",
        )
        reg.register(
            self.progress_gauge,
            "Form Tamamlanma İlerleme Çubuğu",
            "İlerleme Çubuğu (Gauge)",
            "Zorunlu alanları ve sepeti doldurdukça %0'dan %100'e yükselir.",
            "Salt görsel/durum göstergesidir; değeri üstündeki etiketten ve durum çubuğundan da okunur.",
            "İşletim sistemindeki ProgressBar (Gauge) bileşenini öğretir.",
        )
        reg.register(
            self.receipt_txt,
            "Canlı Sipariş Fişi Önizlemesi",
            "Salt Okunur Çok Satırlı Metin (TextCtrl TE_READONLY)",
            "Siparişin tamamını Yukarı/Aşağı Ok tuşlarıyla satır satır okuyabilirsiniz.",
            "Ok tuşlarıyla satırlar arasında gezinin, Ctrl+A ve Ctrl+C ile tamamını kopyalayabilirsiniz.",
            "Formda yaptığınız tüm seçimlerin canlı özetini erişilebilir metin olarak sunar.",
        )
        reg.register(
            self.save_btn,
            "Fişi Kaydet",
            "Düğme + Dosya Kaydet Diyaloğu (FileDialog FD_SAVE)",
            "Siparişi .txt fiş veya .json veri dosyası olarak kaydeder (Ctrl+S).",
            "Standart Windows Dosya Kaydet penceresinde dosya adı yazıp Enter'a basın.",
            "İşletim sisteminin Dosya Kaydet (SaveFileDialog) penceresini öğretir.",
        )
        reg.register(
            self.load_btn,
            "Sipariş Yükle",
            "Düğme + Dosya Aç Diyaloğu (FileDialog FD_OPEN)",
            "Daha önce kaydedilmiş bir .json sipariş dosyasını geri yükler (Ctrl+O).",
            "Standart Windows Dosya Aç penceresinde dosya seçip Enter'a basın.",
            "İşletim sisteminin Dosya Aç (OpenFileDialog) penceresini öğretir.",
        )
        reg.register(
            self.reset_btn,
            "Formu Sıfırla",
            "Düğme + Onay Mesaj Kutusu (MessageDialog)",
            "Onay aldıktan sonra tüm alanları ve sepeti temizler.",
            "Açılan Evet/Hayır onay kutusunda Sol/Sağ Ok veya E/H tuşlarıyla karar verin.",
            "Yıkıcı işlemler öncesi kullanıcı onayı alan MessageDialog kullanımını öğretir.",
        )
        reg.register(
            self.submit_btn,
            "Siparişi Gönder",
            "Varsayılan Düğme + İlerleme Diyaloğu (Default Button + ProgressDialog)",
            "Formu doğrular; eksik alan varsa doğrudan o alana odaklanır, tamamsa siparişi gönderir.",
            "Ctrl+Enter ile herhangi bir sekmeden veya burada Space/Enter ile çalıştırabilirsiniz.",
            "Form doğrulaması, otomatik hata odağı ve aşamalı ProgressDialog deneyimini sunar.",
        )

    def refresh_cart(self) -> None:
        prev_sel = self.cart_list.GetFirstSelected()
        self.cart_list.DeleteAllItems()
        for idx, item in enumerate(self.frame.state.items):
            row = self.cart_list.InsertItem(idx, item.name)
            self.cart_list.SetItem(row, 1, item.details)
            self.cart_list.SetItem(row, 2, str(item.quantity))
            self.cart_list.SetItem(row, 3, format_tl(item.unit_price))
            self.cart_list.SetItem(row, 4, format_tl(item.subtotal))
        count = self.cart_list.GetItemCount()
        if count > 0:
            sel = min(max(0, prev_sel), count - 1) if prev_sel >= 0 else count - 1
            self.cart_list.Select(sel)
            self.cart_list.Focus(sel)

    def refresh_summary(self) -> None:
        pct = self.frame.state.completion_percent()
        self.progress_gauge.SetValue(pct)
        self.progress_label.SetLabel(f"Form Tamamlanma Oranı: %{pct}")
        pos = self.receipt_txt.GetInsertionPoint()
        self.receipt_txt.ChangeValue(self.frame.state.format_receipt())
        self.receipt_txt.SetInsertionPoint(min(pos, self.receipt_txt.GetLastPosition()))

    def load_from_state(self) -> None:
        s = self.frame.state
        if s.payment_method in PAYMENT_METHODS:
            self.payment_radio.SetSelection(PAYMENT_METHODS.index(s.payment_method))
        online = s.payment_method == "Online Kart ile Ödeme"
        self.card_last4_ctrl.Enable(online)
        self.card_last4_ctrl.ChangeValue(s.card_last4)
        self.refresh_cart()
        self.refresh_summary()

    def _get_selected_index(self) -> int:
        return self.cart_list.GetFirstSelected()

    def _adjust_selected_qty(self, delta: int) -> None:
        idx = self._get_selected_index()
        if idx < 0:
            self.frame.announce("Önce sepet tablosundan bir ürün seçin.")
            return
        name = self.frame.state.items[idx].name
        new_qty = self.frame.state.update_quantity(idx, delta)
        self.frame.refresh_cart_and_totals()
        if new_qty == 0:
            self.frame.announce(
                f"{name} sepetten çıkarıldı. Yeni toplam: {format_tl(self.frame.state.grand_total)}"
            )
        elif new_qty is not None:
            self.frame.announce(
                f"{name} adedi {new_qty} oldu. Yeni toplam: {format_tl(self.frame.state.grand_total)}"
            )

    def _delete_selected_item(self) -> None:
        idx = self._get_selected_index()
        if idx < 0:
            self.frame.announce("Silmek için önce sepetten bir ürün seçin.")
            return
        removed = self.frame.state.remove_item(idx)
        self.frame.refresh_cart_and_totals()
        if removed:
            self.frame.announce(
                f"{removed.name} sepetten silindi. Yeni toplam: {format_tl(self.frame.state.grand_total)}"
            )

    def _clear_cart(self) -> None:
        if not self.frame.state.items:
            self.frame.announce("Sepet zaten boş.")
            return
        with wx.MessageDialog(
            self.frame,
            "Sepetteki tüm ürünleri silmek istediğinize emin misiniz?",
            "Sepeti Temizle",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        ) as dlg:
            if dlg.ShowModal() == wx.ID_YES:
                self.frame.state.items.clear()
                self.frame.refresh_cart_and_totals()
                self.frame.announce("Sepetteki tüm ürünler temizlendi.")

    def _on_cart_key(self, event: wx.KeyEvent) -> None:
        key = event.GetKeyCode()
        if key in (wx.WXK_DELETE, wx.WXK_NUMPAD_DELETE):
            self._delete_selected_item()
            return
        if key in (ord("+"), wx.WXK_NUMPAD_ADD):
            self._adjust_selected_qty(+1)
            return
        if key in (ord("-"), wx.WXK_NUMPAD_SUBTRACT):
            self._adjust_selected_qty(-1)
            return
        event.Skip()

    def _on_cart_context_menu(self, _event: wx.ContextMenuEvent) -> None:
        menu = wx.Menu()
        id_inc = wx.NewIdRef()
        id_dec = wx.NewIdRef()
        id_del = wx.NewIdRef()
        id_info = wx.NewIdRef()
        id_clear = wx.NewIdRef()

        has_sel = self._get_selected_index() >= 0
        mi_inc = menu.Append(id_inc, "Adet &Artır (+)")
        mi_dec = menu.Append(id_dec, "Adet A&zalt (-)")
        mi_del = menu.Append(id_del, "Seçili Ürünü &Sil (Delete)")
        mi_info = menu.Append(id_info, "Seçili Ürün &Bilgisi")
        menu.AppendSeparator()
        mi_clear = menu.Append(id_clear, "Sepeti &Temizle")

        for mi in (mi_inc, mi_dec, mi_del, mi_info):
            mi.Enable(has_sel)
        mi_clear.Enable(bool(self.frame.state.items))

        self.Bind(wx.EVT_MENU, lambda _e: self._adjust_selected_qty(+1), id=id_inc)
        self.Bind(wx.EVT_MENU, lambda _e: self._adjust_selected_qty(-1), id=id_dec)
        self.Bind(wx.EVT_MENU, lambda _e: self._delete_selected_item(), id=id_del)
        self.Bind(wx.EVT_MENU, self._on_show_selected_info, id=id_info)
        self.Bind(wx.EVT_MENU, lambda _e: self._clear_cart(), id=id_clear)

        self.cart_list.PopupMenu(menu)
        menu.Destroy()

    def _on_show_selected_info(self, _event: wx.CommandEvent) -> None:
        idx = self._get_selected_index()
        if idx < 0:
            return
        item = self.frame.state.items[idx]
        msg = (
            f"Ürün: {item.name}\n"
            f"Adet: {item.quantity}\n"
            f"Birim Fiyat: {format_tl(item.unit_price)}\n"
            f"Ara Toplam: {format_tl(item.subtotal)}\n\n"
            f"Özellikler:\n{item.details}"
        )
        with wx.MessageDialog(
            self.frame, msg, "Seçili Ürün Bilgisi", wx.OK | wx.ICON_INFORMATION
        ) as dlg:
            dlg.ShowModal()

    def _on_payment_change(self, _event: wx.CommandEvent) -> None:
        method = PAYMENT_METHODS[self.payment_radio.GetSelection()]
        self.frame.state.payment_method = method
        online = method == "Online Kart ile Ödeme"
        self.card_last4_ctrl.Enable(online)
        self.frame.refresh_summary_and_progress()
        if online:
            self.frame.announce(
                "Online kart ödemesi seçildi. Kartın son 4 hanesi alanı etkinleştirildi."
            )
        else:
            self.frame.announce(f"Ödeme yöntemi: {method}")

    def _on_card_change(self, _event: wx.CommandEvent) -> None:
        self.frame.state.card_last4 = self.card_last4_ctrl.GetValue()
        self.frame.refresh_summary_and_progress()

    def get_control_map(self) -> dict[str, wx.Window]:
        return {"card_last4": self.card_last4_ctrl}


# =============================================================================
# 5. ANA PENCERE (MENUBAR, TOOLBAR, STATUSBAR, NOTEBOOK, DİYALOGLAR)
# =============================================================================


class PizzaOrderFrame(wx.Frame):
    """Tüm bileşenleri, menüleri, araç çubuğunu ve erişilebilirlik katmanını yöneten ana pencere."""

    def __init__(self) -> None:
        super().__init__(None, title=APP_TITLE, size=(920, 700))
        self.SetMinSize((760, 560))

        self.state = OrderState()
        self.announcer = UIAAnnouncer()
        self.help_registry = HelpRegistry(self._update_hint_status)

        self._build_statusbar()
        self._build_menubar()
        self._build_toolbar()
        self._build_main_body()
        self._bind_global_events()

        self.refresh_cart_and_totals()
        self.Centre()
        wx.CallAfter(self.customer_tab.name_ctrl.SetFocus)

    def _build_statusbar(self) -> None:
        self.statusbar = self.CreateStatusBar(3)
        self.statusbar.SetStatusWidths([-3, -2, -1])
        self.statusbar.SetStatusText(
            "Hazır. Odaktaki bileşen için F1, kısayollar için F2 tuşuna basın.", 0
        )
        self.statusbar.SetStatusText("Sepet: 0 ürün | Toplam: 0,00 TL", 1)
        self.statusbar.SetStatusText("Eğitim: Açık | %0", 2)

    def _build_menubar(self) -> None:
        menubar = wx.MenuBar()

        # --- Dosya Menüsü ---
        file_menu = wx.Menu()
        self.id_new = wx.NewIdRef()
        self.id_open = wx.NewIdRef()
        self.id_save = wx.NewIdRef()
        file_menu.Append(self.id_new, "&Yeni Sipariş\tCtrl+N", "Formu sıfırla")
        file_menu.Append(self.id_open, "Sipariş &Yükle...\tCtrl+O", "JSON sipariş dosyasını aç")
        file_menu.Append(self.id_save, "Fişi &Kaydet...\tCtrl+S", "Sipariş fişini kaydet")
        file_menu.AppendSeparator()
        file_menu.Append(wx.ID_EXIT, "&Çıkış\tAlt+F4", "Uygulamadan çık")
        menubar.Append(file_menu, "&Dosya")

        # --- Sipariş Menüsü ---
        order_menu = wx.Menu()
        self.id_coupon = wx.NewIdRef()
        self.id_branch = wx.NewIdRef()
        self.id_allergen = wx.NewIdRef()
        self.id_submit = wx.NewIdRef()

        order_menu.Append(self.id_coupon, "İndirim &Kuponu Gir...\tCtrl+K")
        order_menu.Append(self.id_branch, "&Şube Seç...")
        order_menu.Append(self.id_allergen, "&Alerjen Filtresi Seç...")
        order_menu.AppendSeparator()

        # Radyo menü öğeleri içeren Alt Menü (Submenu + ITEM_RADIO)
        mode_submenu = wx.Menu()
        self.id_mode_std = wx.NewIdRef()
        self.id_mode_fast = wx.NewIdRef()
        self.id_mode_student = wx.NewIdRef()
        mode_submenu.AppendRadioItem(self.id_mode_std, "&Standart Sipariş")
        mode_submenu.AppendRadioItem(self.id_mode_fast, "&Hızlı Sipariş")
        mode_submenu.AppendRadioItem(self.id_mode_student, "&Öğrenci Menüsü Modu")
        mode_submenu.Check(self.id_mode_std, True)
        order_menu.AppendSubMenu(mode_submenu, "Sipariş &Modu")

        order_menu.AppendSeparator()
        order_menu.Append(self.id_submit, "Siparişi &Gönder\tCtrl+Enter")
        menubar.Append(order_menu, "&Sipariş")

        # --- Görünüm & Eğitim Menüsü (ITEM_CHECK + ITEM_RADIO) ---
        view_menu = wx.Menu()
        self.id_learning = wx.NewIdRef()
        self.id_live_announce = wx.NewIdRef()
        self.id_show_toolbar = wx.NewIdRef()
        self.id_show_statusbar = wx.NewIdRef()
        self.id_hint_verbose = wx.NewIdRef()
        self.id_hint_compact = wx.NewIdRef()

        self.mi_learning = view_menu.AppendCheckItem(
            self.id_learning, "&Eğitim İpuçları (Durum Çubuğu)"
        )
        self.mi_learning.Check(True)

        self.mi_announce = view_menu.AppendCheckItem(
            self.id_live_announce, "&Canlı Ekran Okuyucu Anonsları (UIA)"
        )
        self.mi_announce.Check(True)

        view_menu.AppendSeparator()
        hint_sub = wx.Menu()
        hint_sub.AppendRadioItem(self.id_hint_verbose, "&Ayrıntılı İpuçları")
        hint_sub.AppendRadioItem(self.id_hint_compact, "&Kısa İpuçları")
        hint_sub.Check(self.id_hint_verbose, True)
        view_menu.AppendSubMenu(hint_sub, "İpucu &Düzeyi")

        view_menu.AppendSeparator()
        self.mi_toolbar = view_menu.AppendCheckItem(self.id_show_toolbar, "A&raç Çubuğunu Göster")
        self.mi_toolbar.Check(True)
        self.mi_statusbar = view_menu.AppendCheckItem(
            self.id_show_statusbar, "&Durum Çubuğunu Göster"
        )
        self.mi_statusbar.Check(True)
        menubar.Append(view_menu, "&Görünüm")

        # --- Yardım Menüsü ---
        help_menu = wx.Menu()
        self.id_help_ctrl = wx.NewIdRef()
        self.id_shortcuts = wx.NewIdRef()
        help_menu.Append(self.id_help_ctrl, "Odaktaki &Bileşen Rehberi\tF1")
        help_menu.Append(self.id_shortcuts, "&Klavye Kısayolları ve Bileşen Listesi\tF2")
        help_menu.AppendSeparator()
        help_menu.Append(wx.ID_ABOUT, "&Hakkında")
        menubar.Append(help_menu, "&Yardım")

        self.SetMenuBar(menubar)

        # Menü olayları
        self.Bind(wx.EVT_MENU, self.on_new_order, id=self.id_new)
        self.Bind(wx.EVT_MENU, self.on_load_order, id=self.id_open)
        self.Bind(wx.EVT_MENU, self.on_save_order, id=self.id_save)
        self.Bind(wx.EVT_MENU, lambda _e: self.Close(), id=wx.ID_EXIT)

        self.Bind(wx.EVT_MENU, lambda _e: self.open_coupon_dialog(), id=self.id_coupon)
        self.Bind(wx.EVT_MENU, lambda _e: self.open_branch_dialog(), id=self.id_branch)
        self.Bind(wx.EVT_MENU, lambda _e: self.open_allergen_dialog(), id=self.id_allergen)
        self.Bind(wx.EVT_MENU, self.on_submit_order, id=self.id_submit)

        self.Bind(
            wx.EVT_MENU,
            lambda _e: self._set_order_mode("Standart Sipariş"),
            id=self.id_mode_std,
        )
        self.Bind(
            wx.EVT_MENU,
            lambda _e: self._set_order_mode("Hızlı Sipariş"),
            id=self.id_mode_fast,
        )
        self.Bind(
            wx.EVT_MENU,
            lambda _e: self._set_order_mode("Öğrenci Menüsü Modu"),
            id=self.id_mode_student,
        )

        self.Bind(wx.EVT_MENU, self._on_toggle_learning, id=self.id_learning)
        self.Bind(wx.EVT_MENU, self._on_toggle_announce, id=self.id_live_announce)
        self.Bind(wx.EVT_MENU, lambda _e: self._set_hint_verbose(True), id=self.id_hint_verbose)
        self.Bind(wx.EVT_MENU, lambda _e: self._set_hint_verbose(False), id=self.id_hint_compact)
        self.Bind(wx.EVT_MENU, self._on_toggle_toolbar, id=self.id_show_toolbar)
        self.Bind(wx.EVT_MENU, self._on_toggle_statusbar, id=self.id_show_statusbar)

        self.Bind(wx.EVT_MENU, self.on_show_component_help, id=self.id_help_ctrl)
        self.Bind(wx.EVT_MENU, self.on_show_shortcuts, id=self.id_shortcuts)
        self.Bind(wx.EVT_MENU, self.on_about, id=wx.ID_ABOUT)

    def _get_art_bitmap(self, art_id: bytes) -> wx.Bitmap:
        bmp = wx.ArtProvider.GetBitmap(art_id, wx.ART_TOOLBAR, (16, 16))
        if not bmp.IsOk():
            bmp = wx.Bitmap(16, 16)
        return bmp

    def _build_toolbar(self) -> None:
        self.toolbar = self.CreateToolBar(wx.TB_HORIZONTAL | wx.TB_TEXT)
        self.toolbar.SetToolBitmapSize((16, 16))

        self.toolbar.AddTool(
            self.id_new,
            "Yeni",
            self._get_art_bitmap(wx.ART_NEW),
            "Yeni sipariş başlat (Ctrl+N)",
        )
        self.toolbar.AddTool(
            self.id_open,
            "Yükle",
            self._get_art_bitmap(wx.ART_FILE_OPEN),
            "Kayıtlı sipariş yükle (Ctrl+O)",
        )
        self.toolbar.AddTool(
            self.id_save,
            "Kaydet",
            self._get_art_bitmap(wx.ART_FILE_SAVE),
            "Sipariş fişini kaydet (Ctrl+S)",
        )
        self.toolbar.AddSeparator()
        self.toolbar.AddTool(
            self.id_coupon,
            "Kupon",
            self._get_art_bitmap(wx.ART_TIP),
            "İndirim kuponu gir (Ctrl+K)",
        )
        self.tb_learning = self.toolbar.AddCheckTool(
            self.id_learning,
            "Eğitim Modu",
            self._get_art_bitmap(wx.ART_INFORMATION),
            shortHelp="Durum çubuğu eğitim ipuçlarını aç/kapat",
        )
        self.toolbar.ToggleTool(self.id_learning, True)
        self.toolbar.AddSeparator()
        self.toolbar.AddTool(
            self.id_help_ctrl,
            "Rehber (F1)",
            self._get_art_bitmap(wx.ART_HELP),
            "Odaktaki bileşenin kullanım rehberini aç (F1)",
        )
        self.toolbar.Realize()

    def _build_main_body(self) -> None:
        main_panel = wx.Panel(self)
        sizer = wx.BoxSizer(wx.VERTICAL)

        self.notebook = wx.Notebook(main_panel)
        self.notebook.SetName("Sipariş Adımları Sekme Çubuğu")

        self.customer_tab = CustomerTab(self.notebook, self)
        self.pizza_tab = PizzaBuilderTab(self.notebook, self)
        self.catalog_tab = CatalogTab(self.notebook, self)
        self.delivery_tab = DeliveryTab(self.notebook, self)
        self.cart_tab = CartPaymentTab(self.notebook, self)

        self.notebook.AddPage(self.customer_tab, "1. Müşteri & Adres")
        self.notebook.AddPage(self.pizza_tab, "2. Pizza Tasarımı")
        self.notebook.AddPage(self.catalog_tab, "3. Menü Ağacı & Yan Ürünler")
        self.notebook.AddPage(self.delivery_tab, "4. Teslimat & Zamanlama")
        self.notebook.AddPage(self.cart_tab, "5. Sepet & Ödeme")

        self.help_registry.register(
            self.notebook,
            "Sipariş Adımları Sekme Çubuğu",
            "Sekme Kontrolü (Notebook / TabControl)",
            "Sol/Sağ Ok veya Ctrl+Tab / Ctrl+Shift+Tab ile sekmeler arasında geçin.",
            "Sekme başlığındayken Sol/Sağ Ok ile sekmeleri değiştirin; herhangi bir sekmenin içindeyken Ctrl+Tab sonraki sekmeye, Ctrl+Shift+Tab önceki sekmeye geçer.",
            "Formu mantıksal sayfalara bölen yerel TabControl bileşenini öğretir.",
        )

        sizer.Add(self.notebook, 1, wx.ALL | wx.EXPAND, 4)
        main_panel.SetSizer(sizer)

        self.notebook.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self._on_tab_changed)

    def _bind_global_events(self) -> None:
        self.Bind(wx.EVT_CHAR_HOOK, self._on_char_hook)

    def _on_char_hook(self, event: wx.KeyEvent) -> None:
        key = event.GetKeyCode()
        ctrl = event.ControlDown()
        if key == wx.WXK_F1:
            self.on_show_component_help(None)
            return
        if key == wx.WXK_F2:
            self.on_show_shortcuts(None)
            return
        if key == wx.WXK_F6:
            self._cycle_region_focus()
            return
        if ctrl and key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            self.on_submit_order(None)
            return
        event.Skip()

    def _cycle_region_focus(self) -> None:
        focused = wx.Window.FindFocus()
        if focused is self.notebook:
            page = self.notebook.GetCurrentPage()
            if page:
                page.SetFocus()
                self.announce(
                    f"{self.notebook.GetPageText(self.notebook.GetSelection())} içeriğine odaklanıldı."
                )
        else:
            self.notebook.SetFocus()
            self.announce(
                f"Sekme çubuğuna odaklanıldı: {self.notebook.GetPageText(self.notebook.GetSelection())}"
            )

    def _on_tab_changed(self, event: wx.BookCtrlEvent) -> None:
        idx = event.GetSelection()
        if idx == 4:
            self.cart_tab.refresh_summary()
        event.Skip()

    # --- Durum Çubuğu ve Canlı Anons ---

    def _update_hint_status(self, text: str) -> None:
        if self.statusbar and self.statusbar.IsShown():
            self.statusbar.SetStatusText(text, 0)

    def announce(self, message: str) -> None:
        if self.statusbar and self.statusbar.IsShown():
            self.statusbar.SetStatusText(message, 0)
        self.announcer.announce(self, message)

    def refresh_summary_and_progress(self) -> None:
        self.cart_tab.refresh_summary()
        self._update_status_panels()

    def refresh_cart_and_totals(self) -> None:
        self.cart_tab.refresh_cart()
        self.cart_tab.refresh_summary()
        self._update_status_panels()

    def _update_status_panels(self) -> None:
        if not self.statusbar:
            return
        count = self.state.total_item_count
        total = format_tl(self.state.grand_total)
        pct = self.state.completion_percent()
        mode_txt = "Açık" if self.help_registry.learning_mode else "Kapalı"
        self.statusbar.SetStatusText(f"Sepet: {count} ürün | Toplam: {total}", 1)
        self.statusbar.SetStatusText(f"Eğitim: {mode_txt} | %{pct}", 2)

    def add_item_to_cart(self, item: OrderItem) -> None:
        self.state.add_item(item)
        self.refresh_cart_and_totals()
        self.announce(
            f"{item.quantity} adet {item.name} sepete eklendi. "
            f"Sepette {self.state.total_item_count} ürün, toplam {format_tl(self.state.grand_total)}."
        )

    # --- Menü & Görünüm Eylemleri ---

    def _set_order_mode(self, mode: str) -> None:
        self.state.order_mode = mode
        self.refresh_summary_and_progress()
        self.announce(f"Sipariş modu değiştirildi: {mode}")

    def _on_toggle_learning(self, _event: wx.CommandEvent) -> None:
        new_val = not self.help_registry.learning_mode
        self.help_registry.learning_mode = new_val
        self.mi_learning.Check(new_val)
        self.toolbar.ToggleTool(self.id_learning, new_val)
        self._update_status_panels()
        msg = (
            "Eğitim ipuçları açıldı. Durum çubuğunda her bileşenin klavye ipucu gösterilecek."
            if new_val
            else "Eğitim ipuçları kapatıldı. Yalnızca normal sipariş modu aktif."
        )
        self.announce(msg)

    def _on_toggle_announce(self, _event: wx.CommandEvent) -> None:
        checked = self.mi_announce.IsChecked()
        self.announcer.enabled = checked
        if checked:
            self.announce("Canlı ekran okuyucu anonsları açıldı.")
        elif self.statusbar:
            self.statusbar.SetStatusText("Canlı ekran okuyucu anonsları kapatıldı.", 0)

    def _set_hint_verbose(self, verbose: bool) -> None:
        self.help_registry.verbose_hints = verbose
        self.announce(
            "Ayrıntılı eğitim ipuçları seçildi." if verbose else "Kısa eğitim ipuçları seçildi."
        )

    def _on_toggle_toolbar(self, _event: wx.CommandEvent) -> None:
        show = self.mi_toolbar.IsChecked()
        self.toolbar.Show(show)
        self.SendSizeEvent()
        self.announce("Araç çubuğu gösterildi." if show else "Araç çubuğu gizlendi.")

    def _on_toggle_statusbar(self, _event: wx.CommandEvent) -> None:
        show = self.mi_statusbar.IsChecked()
        self.statusbar.Show(show)
        self.SendSizeEvent()
        self.announcer.announce(
            self, "Durum çubuğu gösterildi." if show else "Durum çubuğu gizlendi."
        )

    # --- Standart İşletim Sistemi Diyalogları ---

    def open_coupon_dialog(self) -> None:
        with wx.TextEntryDialog(
            self,
            "İndirim kuponu kodunuzu girin (Örnek: PIZZA10, ERISIM20, HOSGELDIN).\n"
            "Mevcut kuponu kaldırmak için boş bırakıp Tamam'a basın:",
            "İndirim Kuponu",
            value=self.state.coupon_code,
        ) as dlg:
            if dlg.ShowModal() == wx.ID_OK:
                ok, message = self.state.apply_coupon(dlg.GetValue())
                self.refresh_cart_and_totals()
                if ok:
                    self.announce(
                        f"{message} Yeni toplam: {format_tl(self.state.grand_total)}"
                    )
                else:
                    with wx.MessageDialog(
                        self, message, "Geçersiz Kupon", wx.OK | wx.ICON_WARNING
                    ) as warn:
                        warn.ShowModal()

    def open_branch_dialog(self) -> None:
        with wx.SingleChoiceDialog(
            self,
            "Siparişinizi hazırlayacak şubeyi seçin:",
            "Şube Seçimi",
            BRANCHES,
        ) as dlg:
            if self.state.branch in BRANCHES:
                dlg.SetSelection(BRANCHES.index(self.state.branch))
            if dlg.ShowModal() == wx.ID_OK:
                self.state.branch = dlg.GetStringSelection()
                self.delivery_tab.branch_txt.SetValue(self.state.branch)
                self.refresh_summary_and_progress()
                self.announce(f"Şube seçildi: {self.state.branch}")

    def open_allergen_dialog(self) -> None:
        with wx.MultiChoiceDialog(
            self,
            "Siparişinizde bulunmasını istemediğiniz alerjenleri işaretleyin:",
            "Alerjen Filtresi",
            ALLERGEN_FILTERS,
        ) as dlg:
            pre = [
                i
                for i, name in enumerate(ALLERGEN_FILTERS)
                if name in self.state.excluded_allergens
            ]
            dlg.SetSelections(pre)
            if dlg.ShowModal() == wx.ID_OK:
                chosen = [ALLERGEN_FILTERS[i] for i in dlg.GetSelections()]
                self.state.excluded_allergens = chosen
                summary = ", ".join(chosen) if chosen else "Seçili alerjen kısıtlaması yok"
                self.delivery_tab.allergen_txt.SetValue(summary)
                self.refresh_summary_and_progress()
                self.announce(f"Alerjen filtresi güncellendi: {summary}")

    def on_save_order(self, _event: Optional[wx.CommandEvent]) -> None:
        self.customer_tab.sync_to_state()
        wildcard = (
            "Metin Sipariş Fişi (*.txt)|*.txt|"
            "Sipariş Veri Dosyası (*.json)|*.json"
        )
        with wx.FileDialog(
            self,
            message="Sipariş Fişini veya Verisini Kaydet",
            defaultFile="pizza_siparis.txt",
            wildcard=wildcard,
            style=wx.FD_SAVE | wx.FD_OVERWRITE_PROMPT,
        ) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = Path(dlg.GetPath())
            try:
                if dlg.GetFilterIndex() == 1 or path.suffix.lower() == ".json":
                    path.write_text(
                        json.dumps(self.state.to_dict(), ensure_ascii=False, indent=2),
                        encoding="utf-8",
                    )
                else:
                    path.write_text(self.state.format_receipt(), encoding="utf-8")
                self.announce(f"Sipariş kaydedildi: {path.name}")
            except OSError as exc:
                with wx.MessageDialog(
                    self,
                    f"Dosya kaydedilemedi:\n{exc}",
                    "Kaydetme Hatası",
                    wx.OK | wx.ICON_ERROR,
                ) as err:
                    err.ShowModal()

    def on_load_order(self, _event: Optional[wx.CommandEvent]) -> None:
        with wx.FileDialog(
            self,
            message="Kayıtlı Sipariş Dosyasını Yükle",
            wildcard="Sipariş Veri Dosyası (*.json)|*.json",
            style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
        ) as dlg:
            if dlg.ShowModal() != wx.ID_OK:
                return
            path = Path(dlg.GetPath())
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                self.state = OrderState.from_dict(data)
                self.customer_tab.load_from_state()
                self.delivery_tab.load_from_state()
                self.cart_tab.load_from_state()
                self._update_status_panels()
                self.announce(
                    f"Sipariş yüklendi: {path.name}. "
                    f"Sepette {self.state.total_item_count} ürün, toplam {format_tl(self.state.grand_total)}."
                )
            except Exception as exc:
                with wx.MessageDialog(
                    self,
                    f"Sipariş dosyası okunamadı:\n{exc}",
                    "Yükleme Hatası",
                    wx.OK | wx.ICON_ERROR,
                ) as err:
                    err.ShowModal()

    def on_new_order(self, _event: Optional[wx.CommandEvent]) -> None:
        with wx.MessageDialog(
            self,
            "Tüm form alanları ve sepet temizlenecek. Yeni sipariş başlatılsın mı?",
            "Yeni Sipariş Onayı",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
        ) as dlg:
            if dlg.ShowModal() != wx.ID_YES:
                return
        self.state = OrderState()
        self.customer_tab.load_from_state()
        self.pizza_tab.reset_defaults()
        self.delivery_tab.load_from_state()
        self.cart_tab.load_from_state()
        self._update_status_panels()
        self.notebook.SetSelection(0)
        wx.CallAfter(self.customer_tab.name_ctrl.SetFocus)
        self.announce("Form sıfırlandı. Yeni sipariş için hazırsınız.")

    def on_submit_order(self, _event: Optional[wx.CommandEvent]) -> None:
        self.customer_tab.sync_to_state()
        error = self.state.validate()
        if error is not None:
            tab_idx, ctrl_key, err_msg = error
            with wx.MessageDialog(
                self,
                f"Sipariş gönderilemedi:\n\n{err_msg}",
                "Eksik veya Hatalı Bilgi",
                wx.OK | wx.ICON_WARNING,
            ) as dlg:
                dlg.ShowModal()
            self._focus_validation_target(tab_idx, ctrl_key)
            return

        # Standart ProgressDialog ile sipariş gönderim simülasyonu
        steps = [
            (25, "Sipariş bilgileri şubeye iletiliyor..."),
            (55, "Ödeme ve kupon bilgileri doğrulanıyor..."),
            (85, "Fırın sırası ayrılıyor..."),
            (100, "Siparişiniz onaylandı!"),
        ]
        cancelled = False
        with wx.ProgressDialog(
            "Sipariş Gönderiliyor",
            "Bağlantı kuruluyor...",
            maximum=100,
            parent=self,
            style=wx.PD_APP_MODAL | wx.PD_AUTO_HIDE | wx.PD_CAN_ABORT,
        ) as pdlg:
            for pct, label in steps:
                keep_going, _skip = pdlg.Update(pct, label)
                if not keep_going:
                    cancelled = True
                    break
                wx.MilliSleep(220)

        if cancelled:
            self.announce("Sipariş gönderimi kullanıcı tarafından iptal edildi.")
            return

        summary = (
            f"Siparişiniz başarıyla alındı!\n\n"
            f"Şube: {self.state.branch}\n"
            f"Teslimat: {self.state.delivery_date} saat {self.state.delivery_time}\n"
            f"Ürün Sayısı: {self.state.total_item_count}\n"
            f"Genel Toplam: {format_tl(self.state.grand_total)}\n"
            f"Ödeme: {self.state.payment_method}"
        )
        with wx.MessageDialog(
            self, summary, "Sipariş Onaylandı", wx.OK | wx.ICON_INFORMATION
        ) as ok_dlg:
            ok_dlg.ShowModal()
        self.announce(
            f"Sipariş onaylandı. Genel toplam {format_tl(self.state.grand_total)}."
        )

    def _focus_validation_target(self, tab_idx: int, ctrl_key: str) -> None:
        self.notebook.SetSelection(tab_idx)
        ctrl_map: dict[str, wx.Window] = {}
        ctrl_map.update(self.customer_tab.get_control_map())
        ctrl_map.update(self.pizza_tab.get_control_map())
        ctrl_map.update(self.cart_tab.get_control_map())
        target = ctrl_map.get(ctrl_key)
        if target is not None:
            if ctrl_key == "tax_no" and not self.customer_tab.extra_pane.IsExpanded():
                self.customer_tab.extra_pane.Expand()
                self.customer_tab.Layout()
                self.customer_tab.FitInside()
            wx.CallAfter(target.SetFocus)

    # --- Eğitim Yardımı (F1 / F2 / Hakkında) ---

    def on_show_component_help(self, _event: Optional[wx.CommandEvent]) -> None:
        prev_focus = wx.Window.FindFocus()
        info = self.help_registry.lookup(prev_focus)
        if info is None:
            info = ComponentHelp(
                title="Ana Pencere",
                control_type="Uygulama Penceresi (Frame)",
                short_hint="Tab ile bileşenlerde, Ctrl+Tab ile sekmelerde gezinebilirsiniz.",
                keyboard_guide="Alt ile Menü Çubuğuna, Ctrl+Tab ile sekmelere, F2 ile tüm kısayollara erişin.",
                purpose="Tüm yerel işletim sistemi kontrollerini deneyimlemeniz için tasarlanmış pizza sipariş formudur.",
            )
        with ComponentHelpDialog(self, info) as dlg:
            dlg.ShowModal()
        if prev_focus:
            wx.CallAfter(prev_focus.SetFocus)

    def on_show_shortcuts(self, _event: Optional[wx.CommandEvent]) -> None:
        prev_focus = wx.Window.FindFocus()
        with ShortcutsDialog(self, self.help_registry.unique_entries()) as dlg:
            dlg.ShowModal()
        if prev_focus:
            wx.CallAfter(prev_focus.SetFocus)

    def on_about(self, _event: wx.CommandEvent) -> None:
        msg = (
            f"{APP_TITLE}\nSürüm: {APP_VERSION}\n\n"
            "Kör ve az gören kullanıcıların ekran okuyucularla (NVDA, JAWS, Narrator) "
            "yerel işletim sistemi bileşenlerini öğrenmesi ve pratik etmesi için "
            "wxPython ile hazırlanmıştır.\n\n"
            f"wxPython Sürümü: {wx.__version__}\n"
            f"Windows UIA Canlı Anons: {'Kullanılabilir' if self.announcer.is_available else 'Devre Dışı'}"
        )
        with wx.MessageDialog(
            self, msg, "Hakkında", wx.OK | wx.ICON_INFORMATION
        ) as dlg:
            dlg.ShowModal()


# =============================================================================
# 6. GİRİŞ NOKTASI
# =============================================================================


class PizzaOrderApp(wx.App):
    def OnInit(self) -> bool:
        self.SetAppName("ErisilebilirPizzaFormu")
        frame = PizzaOrderFrame()
        frame.Show()
        self.SetTopWindow(frame)
        return True


def main() -> None:
    app = PizzaOrderApp(redirect=False)
    app.MainLoop()


if __name__ == "__main__":
    main()
