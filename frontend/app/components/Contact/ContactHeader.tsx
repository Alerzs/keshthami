import { LuArrowDown } from "react-icons/lu";

function ContactHeader() {
  return (
    <header className="mx-auto flex w-full max-w-[500px] flex-col items-center gap-[clamp(8px,2.5cqw,16px)] px-3 text-center">
      {/* Arrow */}
      <div className="flex h-[clamp(36px,10cqw,52px)] w-[clamp(48px,13cqw,68px)] items-center justify-center rounded-2xl bg-[#52744F]">
        <LuArrowDown
          aria-hidden="true"
          className="size-[clamp(22px,6cqw,30px)] text-white"
        />
      </div>

      {/* Title */}
      <h2 className="text-[clamp(13px,3.8cqw,22px)] font-bold leading-[1.8] text-[#52744F]">
        مسیر رشد از یک انتخاب هوشمندانه شروع میشه
      </h2>

      {/* Description */}
      <p className="text-[clamp(12px,3.4cqw,18px)] font-normal leading-[1.9] text-copy-muted">
        شماره تماس را بگذارید تا با کمک کارشناسان، بهترین راه تامین مالی کشتتان
        را پیدا کنید
      </p>
    </header>
  );
}

export default ContactHeader;
