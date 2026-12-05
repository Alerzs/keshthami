import Link from "next/link";
import { LuPhone, LuMessagesSquare } from "react-icons/lu";
import type { FooterProps } from "../../types/interface";

const cardClassName =
  "relative flex min-h-[clamp(72px,20cqw,112px)] w-full flex-col items-center justify-end rounded-[clamp(14px,4cqw,22px)] bg-white px-2 pb-[clamp(12px,4cqw,24px)] pt-[clamp(32px,9cqw,52px)] text-center text-[#52744F] transition-colors hover:bg-[#F9F8EE]";

const iconContainerClassName =
  "absolute left-1/2 top-0 flex size-[clamp(46px,13cqw,72px)] -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-white bg-[#AAA681] text-white";

function FooterSupport({
  phoneNumber,
  consultationHref = "/#contact",
}: FooterProps) {
  return (
    <section className="w-full">
      <h2 className="text-right text-[clamp(17px,5cqw,28px)] font-bold leading-relaxed text-white">
        سوالی درباره ی وام دارید؟
      </h2>

      <div className="mt-[clamp(38px,12cqw,70px)] grid grid-cols-2 gap-[clamp(12px,5cqw,28px)]">
        {/* Phone Call */}
        <a
          href={phoneNumber ? `tel:${phoneNumber}` : undefined}
          aria-disabled={!phoneNumber}
          className={cardClassName}
        >
          <span className={iconContainerClassName}>
            <LuPhone aria-hidden="true" className="size-[60%]" />
          </span>

          <span className="text-[clamp(12px,3.8cqw,20px)] font-bold">
            تماس تلفنی
          </span>
        </a>

        {/* Consultation */}
        <Link href={consultationHref} className={cardClassName}>
          <span className={iconContainerClassName}>
            <LuMessagesSquare aria-hidden="true" className="size-[60%]" />
          </span>

          <span className="text-[clamp(12px,3.8cqw,20px)] font-bold">
            گفتگو با کارشناس
          </span>
        </Link>
      </div>
    </section>
  );
}

export default FooterSupport;
