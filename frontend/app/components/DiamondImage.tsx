import Image from "next/image";
import type { DiamondImageProps } from "../types/interface";

const imagePath = "/assets/images";

function DiamondImage({ src, alt, sizes, className }: DiamondImageProps) {
  return (
    <div
      className={`absolute aspect-square rotate-45 overflow-hidden rounded-[20%] ${className}`}
    >
      <div className="absolute left-1/2 top-1/2 size-[145%] -translate-x-1/2 -translate-y-1/2 -rotate-45">
        <Image
          src={`${imagePath}/${src}`}
          alt={alt}
          fill
          sizes={sizes}
          className="object-cover"
        />
      </div>
    </div>
  );
}

export default DiamondImage;
