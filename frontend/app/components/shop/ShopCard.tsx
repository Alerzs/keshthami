import Image from "next/image";
import Link from "next/link";
import type { CSSProperties } from "react";
import { LuArrowLeft } from "react-icons/lu";

import type { ShopCardProps } from "../../types/interface";

function ShopCard({ category }: ShopCardProps) {
  const { title, slug, image, features, color, textAndActionColor = color } = category;

  return (
    <article
      style={{
        "--category-color": color,
        "--category-contrast": textAndActionColor,
      } as CSSProperties}
      className="flex w-full flex-col gap-[clamp(14px,4cqw,24px)] rounded-2xl bg-white px-[clamp(8px,2.1cqw,16px)] py-[clamp(16px,4.2cqw,26px)]"
    >
      {/* Card Content */}
      <div className="grid grid-cols-[1fr_1fr] items-center gap-[clamp(6px,2cqw,14px)]">
        {/* Product Information */}
        <div className="flex min-w-0 flex-col gap-[clamp(10px,3cqw,18px)]">
          <h3 className="text-[clamp(14px,4.5cqw,25px)] font-bold leading-relaxed text-[var(--category-contrast)]">
            {title}
          </h3>

          {/* Product Features */}
          <ul className="flex flex-col gap-[clamp(6px,1.8cqw,12px)]">
            {features.map((feature) => (
              <li
                key={feature}
                className="flex items-start gap-[clamp(5px,1.5cqw,9px)]"
              >
                <span
                  aria-hidden="true"
                  className="mt-1 size-[clamp(8px,2.7cqw,15px)] shrink-0 rounded-full bg-[var(--category-color)]"
                />

                <span className="min-w-0 text-[clamp(11px,2.9cqw,16px)] leading-[1.7] text-copy-muted">
                  {feature}
                </span>
              </li>
            ))}
          </ul>
        </div>

        {/* Product Image */}
        <div className="relative isolate aspect-[1.15/1] w-full">
          {/* Background Shape */}
          <div
            aria-hidden="true"
            className="absolute bottom-[5%] left-[5%] h-[65%] w-[85%] bg-[var(--category-color)]"
          />

          <Image
            src={image}
            alt={title}
            fill
            sizes="min(calc((100vw - 2 * clamp(10px, 4.6vw, 28px) - 2 * clamp(8px, 2.1vw, 16px) - clamp(6px, 2vw, 14px)) / 2), 273px)"
            className="object-contain"
          />
        </div>
      </div>

      {/* View Products Button */}
      <Link
        href={`/shop/${slug}`}
        className="mx-auto flex min-h-[clamp(36px,8cqw,48px)] w-[68%] items-center justify-center gap-2 rounded-full bg-[var(--category-contrast)] px-3 py-2 text-center text-[clamp(11px,3.3cqw,18px)] font-medium text-white transition-colors duration-200 hover:bg-[color-mix(in_srgb,var(--category-contrast)_90%,black)] focus-visible:outline-2 focus-visible:outline-offset-4 active:bg-[color-mix(in_srgb,var(--category-contrast)_80%,black)]"
      >
        مشاهده محصولات
        <LuArrowLeft
          aria-hidden="true"
          className="size-[clamp(16px,4cqw,24px)] shrink-0"
        />
      </Link>
    </article>
  );
}

export default ShopCard;
