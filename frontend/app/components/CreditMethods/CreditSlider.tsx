"use client";

import { Swiper, SwiperSlide } from "swiper/react";
import { Pagination, A11y } from "swiper/modules";

import CreditCard from "./CreditCard";
import { CREDIT_METHODS } from "../../constants/creditMethods";

import "swiper/css";
import "swiper/css/pagination";
import "../../globals.css";

function CreditSlider() {
  return (
    <div className="credit-slider w-full">
      <Swiper
        dir="rtl"
        modules={[Pagination, A11y]}
        centeredSlides
        grabCursor
        watchSlidesProgress
        initialSlide={1}
        slidesPerView={1.4}
        spaceBetween={12}
        speed={450}
        pagination={{
          clickable: true,
          renderBullet: (index, className) =>
            `<span class="${className}">${index + 1}</span>`,
        }}
        breakpoints={{
          320: {
            slidesPerView: 1.35,
            spaceBetween: 10,
          },
          375: {
            slidesPerView: 1.45,
            spaceBetween: 14,
          },
          430: {
            slidesPerView: 1.5,
            spaceBetween: 16,
          },
          640: {
            slidesPerView: 1.8,
            spaceBetween: 20,
          },
          768: {
            slidesPerView: 2.1,
            spaceBetween: 24,
          },
          1024: {
            slidesPerView: 2.4,
            spaceBetween: 28,
          },
        }}
      >
        {CREDIT_METHODS.map((card) => (
          <SwiperSlide key={card.id}>
            <CreditCard {...card} />
          </SwiperSlide>
        ))}
      </Swiper>
    </div>
  );
}

export default CreditSlider;
