import { features } from "../constants/fakeData";
import HeroBenefits from "./HeroBenefits";

function HeroFeatures() {
  return (
    <section dir="rtl" className="@container w-full">
      <ul className="flex items-start justify-between gap-[1cqw] rounded-2xl bg-[#F5F8F3] px-[2cqw] py-[clamp(16px,4cqw,28px)]">
        {features.map(({ id, title, icon: Icon }) => (
          <li
            key={id}
            className="flex min-w-0 flex-col items-center gap-[clamp(8px,2cqw,14px)]"
          >
            <div className="flex size-[clamp(38px,12cqw,68px)] shrink-0 items-center justify-center rounded-full bg-[#E3EFE1]">
              <Icon
                aria-hidden="true"
                className="size-[clamp(20px,6cqw,34px)] text-[#52744F]"
              />
            </div>

            <span className="text-center text-balance text-[clamp(10px,2.7cqw,16px)] font-medium leading-6 text-[#292929]">
              {title}
            </span>
          </li>
        ))}
      </ul>

      <div className="mx-auto mt-8 mb-8 flex w-full max-w-87.5 flex-col items-center gap-1.5 px-2 text-center sm:mt-10 sm:max-w-[480px]">
        <h2 className="text-[clamp(22px,6cqw,32px)] font-bold leading-relaxed text-[#52744F]">
          چرا حامی کشت؟
        </h2>

        {/* <p className="text-[clamp(13px,3.5cqw,18px)] font-normal leading-[1.9] text-copy-muted">
          از درخواست اعتبار تا تهیه نهاده، یک مسیر روشن و ساده برای ادامه‌ی کشت
        </p> */}
      </div>
      {/* section description */}
      <HeroBenefits />
    </section>
  );
}

export default HeroFeatures;
