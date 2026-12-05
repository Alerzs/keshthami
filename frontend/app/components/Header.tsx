import Link from "next/link";
import { GiHamburgerMenu } from "react-icons/gi";
import { LuUserRound } from "react-icons/lu";
import { MdOutlineNotificationsNone } from "react-icons/md";

function Header() {
  return (
    <header className="w-full">
      <section className="mx-auto flex flex-row-reverse w-full max-w-7xl items-center justify-between px-3 py-3 sm:px-5 sm:py-4 lg:px-8">
        {/* Menu */}
        <div className="flex shrink-0 items-center">
          <button
            type="button"
            aria-label="Menu"
            className="p-2 cursor-pointer"
          >
            <GiHamburgerMenu className="size-5 text-[#52744F] sm:size-6 lg:size-7" />
          </button>
        </div>

        {/* User & Notifications */}
        <div className="flex shrink-0 items-center gap-1 sm:gap-2 lg:gap-3">
          <Link
            href={"/login"}
            type="button"
            aria-label="Profile"
            className="p-2"
          >
            <LuUserRound className="size-6 text-[#52744F] cursor-pointer sm:size-7 lg:size-8" />
          </Link>

          <button type="button" aria-label="Notifications" className="p-2">
            <MdOutlineNotificationsNone className="size-6 text-[#52744F] cursor-pointer sm:size-7 lg:size-8" />
          </button>
        </div>
      </section>
    </header>
  );
}

export default Header;
