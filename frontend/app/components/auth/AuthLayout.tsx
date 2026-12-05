import Image from "next/image";
import type { ReactNode } from "react";

interface AuthLayoutProps {
  children: ReactNode;
}

function AuthLayout({ children }: AuthLayoutProps) {
  return (
    <main
      dir="rtl"
      className="relative isolate flex min-h-dvh w-full flex-col overflow-hidden bg-white"
    >
      {/* Green Background */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-[59.5%] bg-[#52744F]"
      />

      {/* Main Content */}
      <div className="@container mx-auto w-full max-w-[540px] flex-1">
        {children}
      </div>

      {/* Bottom Illustration */}
      <div className="pointer-events-none mx-auto mt-3 w-full max-w-[720px] select-none">
        <Image
          src="/assets/images/login-bg.png"
          alt=""
          width={428}
          height={168}
          sizes="(max-width: 720px) 100vw, 720px"
          className="block h-auto w-full object-contain"
        />
      </div>
    </main>
  );
}

export default AuthLayout;
