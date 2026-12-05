import Image from "next/image";
import DiamondImage from "./DiamondImage";

// Icons
import { LuHandCoins } from "react-icons/lu";
import { FaRegCheckSquare } from "react-icons/fa";
import PrimaryButton from "./PrimaryButton";
import HeroFeatures from "./HeroFeatures";

const imagePath = "/assets/images";
// The collage caps at 580px, with 16px page gutters on narrow screens.
const collageWidth = "min(580px, calc(100vw - 32px))";

function Hero() {
  return (
    <section
      dir="rtl"
      className="mx-auto w-full max-w-[1024px] overflow-hidden px-4 pb-8 pt-5 sm:px-8 sm:pb-12 sm:pt-8 md:px-12"
    >
      {/* Hero Content */}
      <div className="text-center">
        <h1 className="text-[clamp(23px,6.5vw,44px)] font-bold leading-[1.65]">
          <span className="block text-[#52744F]">حامی کشت،</span>

          <span className="block text-[#292929]">اعتبار هم کاشتنیه!</span>
        </h1>

        <p className="mt-3 text-[clamp(14px,4.2vw,26px)] leading-[1.8] text-[#555555] sm:mt-5">
          پلتفرم هوشمند خرید اعتباری
          <br />
          محصولات و خدمات کشاورزی
        </p>
      </div>

      {/* Hero Images */}
      <div
        dir="ltr"
        className="relative mx-auto mt-6 aspect-[1.13/1] w-full max-w-[580px] sm:mt-10"
      >
        {/* Background */}
        <div className="absolute left-[12%] top-[15%] h-[82%] w-[77%] opacity-35">
          <Image
            src={`${imagePath}/Frame 19.png`}
            alt=""
            fill
            sizes={`calc(0.77 * ${collageWidth})`}
            className="object-fill"
          />
        </div>

        {/* Tractor */}
        <DiamondImage
          src="image 3.png"
          alt="تراکتور در زمین کشاورزی"
          sizes={`calc(0.771 * ${collageWidth})`}
          className="left-[46%] top-[9%] w-[37%]"
        />

        {/* Farmers */}
        <DiamondImage
          src="IMG_6871 Farmers planting rice seedlings 1.png"
          alt="کشاورزان در مزرعه"
          sizes={`calc(0.3045 * ${collageWidth})`}
          className="left-[14%] top-[24%] w-[21%]"
        />

        {/* Plant */}
        <DiamondImage
          src="image 4.png"
          alt="رشد گیاه"
          sizes={`calc(0.493 * ${collageWidth})`}
          className="left-[25%] top-[53%] w-[34%]"
        />

        {/* Farm */}
        <DiamondImage
          src="image 1.png"
          alt="زمین کشاورزی"
          sizes={`calc(0.29 * ${collageWidth})`}
          className="left-[69%] top-[55%] w-[20%]"
        />

        {/* Loan Badge */}
        <div
          dir="rtl"
          className="absolute left-[3%] top-[12%] z-10 flex items-center gap-1 whitespace-nowrap rounded-full bg-white px-2 py-1 text-[clamp(10px,2.9vw,18px)] text-[#52744F] shadow-[0_3px_12px_#00000030] sm:gap-2 sm:px-3 sm:py-2"
        >
          <span className="flex size-[clamp(20px,6vw,36px)] shrink-0 items-center justify-center rounded-full bg-[#52744F] text-white">
            <LuHandCoins className="size-[65%]" />
          </span>
          دریافت وام فوری
        </div>

        {/* Partnership Badge */}
        <div
          dir="rtl"
          className="absolute bottom-[13%] right-[1%] z-10 flex items-center gap-1 whitespace-nowrap rounded-full bg-white px-2 py-1 text-[clamp(10px,2.9vw,18px)] text-[#52744F] shadow-[0_3px_12px_#00000030] sm:gap-2 sm:px-3 sm:py-2"
        >
          <span className="flex size-[clamp(20px,6vw,36px)] shrink-0 items-center justify-center rounded-full bg-[#52744F] text-white">
            <FaRegCheckSquare className="size-[65%]" />
          </span>
          مشارکت در کشت
        </div>
      </div>
      <div className="mx-auto mt-10 w-full max-w-[580px] sm:mt-12 md:mt-14">
        <PrimaryButton>درخواست اعتبار خرید</PrimaryButton>
      </div>
      {/* Hero Features */}
      <div className="mx-auto mt-6 w-full max-w-[580px] sm:mt-8">
        <HeroFeatures />
      </div>
    </section>
  );
}

export default Hero;
