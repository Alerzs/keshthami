import FooterSupport from "./FooterSupport";
import FooterAbout from "./FooterAbout";
import FooterLinks from "./FooterLinks";

import type { FooterProps } from "../../types/interface";

function Footer({ phoneNumber, consultationHref }: FooterProps) {
  return (
    <footer dir="rtl" className="w-full bg-[#52744F]">
      <div className="@container mx-auto w-full max-w-170">
        <div className="flex flex-col gap-[clamp(36px,12cqw,72px)] px-[clamp(20px,6cqw,40px)] pb-[clamp(36px,10cqw,64px)] pt-[clamp(36px,10cqw,64px)]">
          <FooterSupport
            phoneNumber={phoneNumber}
            consultationHref={consultationHref}
          />

          <FooterAbout />

          <FooterLinks />
        </div>
      </div>
    </footer>
  );
}

export default Footer;
