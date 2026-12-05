import Image from "next/image";

const imagePath = "/assets/images";

function ContactBackground() {
  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 select-none"
    >
      {/* Right Background */}
      <div className="absolute -right-[6%] top-0 h-[55%] w-[25%]">
        <Image
          src={`${imagePath}/Frame 105.png`}
          alt=""
          fill
          sizes="min(25vw, 160px)"
          className="object-fill"
        />
      </div>

      {/* Left Background */}
      <div className="absolute -left-[6%] bottom-[20%] h-[58%] w-[26%]">
        <Image
          src={`${imagePath}/Frame 110.png`}
          alt=""
          fill
          sizes="min(26vw, 166.4px)"
          className="object-fill"
        />
      </div>
    </div>
  );
}

export default ContactBackground;
