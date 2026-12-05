import Image from "next/image";
import { LuArrowLeft } from "react-icons/lu";
import { FaCheckCircle } from "react-icons/fa";

import type { CreditCardProps } from "../../types/interface";

// Match the slider's breakpoints, subtract slide gaps and card padding,
// and reserve resolution for the active card and rotated image.
function creditImageSizes(rotateImage = false) {
  const scale = rotateImage ? 1.8 : 1;
  return [
    `(min-width: 1024px) ${398 * scale}px`,
    `(min-width: 768px) calc(1.08 * ${scale} * ((100vw + 24px) / 2.1 - 66px))`,
    `(min-width: 640px) calc(1.05 * ${scale} * ((100vw + 20px) / 1.8 - 62px))`,
    `(min-width: 430px) calc(1.05 * ${scale} * ((100vw + 16px) / 1.5 - 50px))`,
    `(min-width: 375px) calc(1.05 * ${scale} * ((100vw + 14px) / 1.45 - 48px))`,
    `calc(1.02 * ${scale} * ((100vw + 10px) / 1.35 - 44px))`,
  ].join(", ");
}

function CreditCard({
  image,
  title,
  description,
  features,
  buttonText,
  rotateImage,
}: CreditCardProps) {
  return (
    <article
      dir="rtl"
      className="flex h-full flex-col rounded-[18px] border border-[#D5D4C5] bg-[#F9F8EE] p-4 shadow-[0_2px_8px_#00000020] sm:p-5"
    >
      {/* Card Image */}
      <div className="relative aspect-[1.8/1] w-full overflow-hidden rounded-xl">
        <Image
          src={image}
          alt={title}
          fill
          sizes={creditImageSizes(rotateImage)}
          className={
            rotateImage ? "rotate-90 scale-[1.8] object-cover" : "object-cover"
          }
        />
      </div>

      {/* Card Content */}
      <div className="mt-3 text-center">
        <h3 className="flex min-h-[3.5em] items-center justify-center text-[clamp(15px,4vw,22px)] font-bold leading-[1.75] text-[#435943]">
          {title}
        </h3>

        <p className="mt-1 text-[clamp(12px,2.7vw,14px)] leading-relaxed text-[#6E653D]">
          {description}
        </p>
      </div>

      {/* Divider */}
      <hr className="my-3 border-[#D5D4C5]" />

      {/* Features */}
      <ul className="flex flex-1 flex-col gap-3">
        {features.map((feature) => (
          <li
            key={feature}
            className="flex items-center gap-2 text-[clamp(12px,3vw,15px)] leading-relaxed text-[#6E653D]"
          >
            <FaCheckCircle aria-hidden="true" className="size-5 shrink-0" />

            <span>{feature}</span>
          </li>
        ))}
      </ul>

      {/* Card Actions */}
      <div className="mt-5 flex items-stretch gap-2">
        <button
          type="button"
          className="flex flex-1 cursor-pointer items-center justify-center gap-1 rounded-lg bg-[#52744F] px-2 py-2.5 text-[clamp(11px,2.5vw,13px)] text-white transition-colors hover:bg-[#456342]"
        >
          <span>{buttonText}</span>

          <LuArrowLeft className="size-4 shrink-0" />
        </button>

        <button
          type="button"
          className="shrink-0 cursor-pointer rounded-lg bg-[#91AF8D] px-2 py-2.5 text-[clamp(11px,2.5vw,13px)] text-[#142312] transition-colors hover:bg-[#7D9D79]"
        >
          بیشتر بدانید!
        </button>
      </div>
    </article>
  );
}

export default CreditCard;
