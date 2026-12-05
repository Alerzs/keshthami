import Image from "next/image";
import PrimaryButton from "./PrimaryButton";
import { benefits } from "../constants/fakeData";

const imagePath = "/assets/images";

function HeroBenefits() {
  return (
    <section dir="rtl" className="mx-auto w-full max-w-140">
      {/* Benefits List */}
      <ul className="@container flex w-full flex-col items-center gap-[clamp(14px,5.06cqw,28px)]">
        {benefits.map(({ id, title, image, width, height }, index) => (
          <li
            key={id}
            className={`flex items-stretch gap-[clamp(6px,2.025cqw,12px)] ${width} ${
              index % 2 !== 0 ? "flex-row-reverse" : "flex-row"
            }`}
          >
            <div className="flex shrink-0 items-center justify-center">
              <div className="relative size-[clamp(46px,17.72cqw,100px)]">
                <Image
                  src={`${imagePath}/${image}`}
                  alt=""
                  fill
                  sizes="clamp(46px, calc(0.1772 * (100vw - 32px)), 100px)"
                  className="object-contain"
                />
              </div>
            </div>

            <div
              className={`flex min-w-0 flex-1 items-center justify-center rounded-[clamp(12px,4.05cqw,22px)] bg-[#F9F8EE] px-[clamp(6px,2cqw,16px)] py-2 ${height}`}
            >
              <p className="text-center text-[clamp(12px,4.55cqw,24px)] font-bold leading-[1.7] text-[#52744F]">
                {title}
              </p>
            </div>
          </li>
        ))}
      </ul>

      {/* Request Button */}
      <div className="mt-7 w-full sm:mt-9">
        <PrimaryButton>همین حالا درخواستت رو ثبت کن</PrimaryButton>
      </div>
    </section>
  );
}

export default HeroBenefits;
