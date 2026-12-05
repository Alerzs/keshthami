import Link from "next/link";
import { FOOTER_LINKS } from "../../constants/footer";

function FooterLinks() {
  return (
    <nav aria-label="دسترسی سریع" className="w-full">
      <h2 className="mb-[clamp(12px,3cqw,20px)] text-[clamp(15px,4cqw,22px)] font-medium text-white">
        دسترسی سریع
      </h2>

      <ul className="grid grid-flow-col grid-cols-2 grid-rows-3 gap-x-[clamp(16px,6cqw,36px)] gap-y-[clamp(8px,2.5cqw,16px)]">
        {FOOTER_LINKS.map(({ id, title, href }) => (
          <li key={id} className="min-w-0">
            <Link
              href={href}
              className="flex items-center gap-[clamp(8px,2.5cqw,14px)] text-[clamp(12px,3.5cqw,18px)] leading-relaxed text-[#EBEFE9] transition-colors hover:text-white"
            >
              <span
                aria-hidden="true"
                className="size-[clamp(10px,3.5cqw,18px)] shrink-0 rounded-full bg-[#AAA681]"
              />

              {title}
            </Link>
          </li>
        ))}
      </ul>
    </nav>
  );
}

export default FooterLinks;
