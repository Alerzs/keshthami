import ShopHeader from "./ShopHeader";
import ShopCard from "./ShopCard";

import { SHOP_CATEGORIES } from "../../constants/shop";
import type { ShopProps } from "../../types/interface";

function Shop({ categories = SHOP_CATEGORIES }: ShopProps) {
  return (
    <section
      dir="rtl"
      className="@container mx-auto w-full max-w-[640px] rounded-[clamp(32px,11.68vw,50px)] bg-[#52744F]"
    >
      <div className="flex flex-col gap-[clamp(20px,6cqw,36px)] px-[clamp(10px,4.6cqw,28px)] pb-[clamp(36px,12cqw,64px)] pt-[clamp(20px,5cqw,32px)]">
        {/* Header */}
        <ShopHeader />

        {/* Shop Categories */}
        <div className="flex flex-col gap-[clamp(18px,5.8cqw,32px)]">
          {categories.map((category) => (
            <ShopCard key={category.id} category={category} />
          ))}
        </div>
      </div>
    </section>
  );
}

export default Shop;
