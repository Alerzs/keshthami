import type { ShopCategory } from "../types/interface";

export const SHOP_CATEGORIES: ShopCategory[] = [
  {
    id: 1,
    title: "سم، کود و نهاده",
    slug: "fertilizers",
    image: "/assets/images/kod.png",
    features: [
      "سموم دفع آفات",
      "کودهای شیمیایی و ارگانیک",
      "بذر و نهاده های کشاورزی",
    ],
    color: "#52744F",
  },
  {
    id: 2,
    title: "لوازم آبیاری",
    slug: "irrigation",
    image: "/assets/images/abyari.png",
    features: [
      "لوله و اتصالات",
      "سیستم آبیاری قطره ای",
      "تجهیزات آبیاری و پمپ",
    ],
    color: "#568EB9",
    textAndActionColor: "#427394",
  },
  {
    id: 3,
    title: "ادوات کشاورزی",
    slug: "equipment",
    image: "/assets/images/teraktor.png",
    features: ["ماشین آلات کشاورزی", "ابزار و تجهیزات", "قطعات و لوازم جانبی"],
    color: "#82743D",
  },
];
