import Image from "next/image";

function FooterAbout() {
  return (
    <section className="flex w-full items-center gap-[clamp(10px,4cqw,24px)]">
      <p className="min-w-0 flex-1 text-right text-[clamp(12px,3.5cqw,19px)] font-normal leading-[1.9] text-[#EBEFE9]">
        حامی کشت پشتوانه مالی کشاورز است؛ با وام، سرمایه کشت و اعتبار خرید
        نهاده، قدرت خرید کشاورز را چند برابر می‌کنیم.
      </p>

      {/* Plant Image */}
      <div className="relative aspect-3/4 w-[25%] max-w-37.5 shrink-0">
        <Image
          src="/assets/images/image 16.png"
          alt=""
          fill
          sizes="calc(0.25 * (min(100vw, 680px) - 2 * clamp(20px, 6vw, 40px)))"
          className="object-contain"
        />
      </div>
    </section>
  );
}

export default FooterAbout;
