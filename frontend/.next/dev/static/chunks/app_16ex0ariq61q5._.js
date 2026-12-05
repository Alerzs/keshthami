(()=>{"use strict";(globalThis.TURBOPACK||(globalThis.TURBOPACK=[])).push(["object"==typeof document?document.currentScript:void 0,"[project]/app/components/CreditMethods/CreditCard.tsx [app-client] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "default",
    ()=>__TURBOPACK__default__export__
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/dist/compiled/react/jsx-dev-runtime.js [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$client$2f$image$2d$component$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$export__Image__as__default$3e$__ = __turbopack_context__.i("[project]/node_modules/next/dist/client/image-component.js [app-client] (ecmascript) <export Image as default>");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$react$2d$icons$2f$lu$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/react-icons/lu/index.mjs [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$react$2d$icons$2f$fa$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/react-icons/fa/index.mjs [app-client] (ecmascript)");
;
;
;
;
// Match the slider's breakpoints, subtract slide gaps and card padding,
// and reserve resolution for the active card and rotated image.
function creditImageSizes(rotateImage = false) {
    const scale = rotateImage ? 1.8 : 1;
    return [
        `(min-width: 1024px) ${398 * scale}px`,
        `(min-width: 768px) calc(1.08 * ${scale} * ((100vw + 24px) / 2.1 - 66px))`,
        `(min-width: 640px) calc(1.05 * ${scale} * ((100vw + 20px) / 1.8 - 62px))`,
        `(min-width: 430px) calc(1.05 * ${scale} * ((100vw + 16px) / 1.5 - 50px))`,
        `(min-width: 375px) calc(1.05 * ${scale} * ((100vw + 14px) / 1.45 - 48px))`,
        `calc(1.02 * ${scale} * ((100vw + 10px) / 1.35 - 44px))`
    ].join(", ");
}
function CreditCard({ image, title, description, features, buttonText, rotateImage }) {
    return /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("article", {
        dir: "rtl",
        className: "flex h-full flex-col rounded-[18px] border border-[#D5D4C5] bg-[#F9F8EE] p-4 shadow-[0_2px_8px_#00000020] sm:p-5",
        children: [
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                className: "relative aspect-[1.8/1] w-full overflow-hidden rounded-xl",
                children: /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$client$2f$image$2d$component$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$export__Image__as__default$3e$__["default"], {
                    src: image,
                    alt: title,
                    fill: true,
                    sizes: creditImageSizes(rotateImage),
                    className: rotateImage ? "rotate-90 scale-[1.8] object-cover" : "object-cover"
                }, void 0, false, {
                    fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                    lineNumber: 36,
                    columnNumber: 9
                }, this)
            }, void 0, false, {
                fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                lineNumber: 35,
                columnNumber: 7
            }, this),
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                className: "mt-3 text-center",
                children: [
                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("h3", {
                        className: "flex min-h-[3.5em] items-center justify-center text-[clamp(15px,4vw,22px)] font-bold leading-[1.75] text-[#435943]",
                        children: title
                    }, void 0, false, {
                        fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                        lineNumber: 49,
                        columnNumber: 9
                    }, this),
                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("p", {
                        className: "mt-1 text-[clamp(12px,2.7vw,14px)] leading-relaxed text-[#6E653D]",
                        children: description
                    }, void 0, false, {
                        fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                        lineNumber: 53,
                        columnNumber: 9
                    }, this)
                ]
            }, void 0, true, {
                fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                lineNumber: 48,
                columnNumber: 7
            }, this),
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("hr", {
                className: "my-3 border-[#D5D4C5]"
            }, void 0, false, {
                fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                lineNumber: 59,
                columnNumber: 7
            }, this),
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("ul", {
                className: "flex flex-1 flex-col gap-3",
                children: features.map((feature)=>/*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("li", {
                        className: "flex items-center gap-2 text-[clamp(12px,3vw,15px)] leading-relaxed text-[#6E653D]",
                        children: [
                            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$react$2d$icons$2f$fa$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__["FaCheckCircle"], {
                                "aria-hidden": "true",
                                className: "size-5 shrink-0"
                            }, void 0, false, {
                                fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                                lineNumber: 68,
                                columnNumber: 13
                            }, this),
                            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                children: feature
                            }, void 0, false, {
                                fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                                lineNumber: 70,
                                columnNumber: 13
                            }, this)
                        ]
                    }, feature, true, {
                        fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                        lineNumber: 64,
                        columnNumber: 11
                    }, this))
            }, void 0, false, {
                fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                lineNumber: 62,
                columnNumber: 7
            }, this),
            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
                className: "mt-5 flex items-stretch gap-2",
                children: [
                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("button", {
                        type: "button",
                        className: "flex flex-1 cursor-pointer items-center justify-center gap-1 rounded-lg bg-[#52744F] px-2 py-2.5 text-[clamp(11px,2.5vw,13px)] text-white transition-colors hover:bg-[#456342]",
                        children: [
                            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("span", {
                                children: buttonText
                            }, void 0, false, {
                                fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                                lineNumber: 81,
                                columnNumber: 11
                            }, this),
                            /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$react$2d$icons$2f$lu$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__["LuArrowLeft"], {
                                className: "size-4 shrink-0"
                            }, void 0, false, {
                                fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                                lineNumber: 83,
                                columnNumber: 11
                            }, this)
                        ]
                    }, void 0, true, {
                        fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                        lineNumber: 77,
                        columnNumber: 9
                    }, this),
                    /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("button", {
                        type: "button",
                        className: "shrink-0 cursor-pointer rounded-lg bg-[#91AF8D] px-2 py-2.5 text-[clamp(11px,2.5vw,13px)] text-[#142312] transition-colors hover:bg-[#7D9D79]",
                        children: "بیشتر بدانید!"
                    }, void 0, false, {
                        fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                        lineNumber: 86,
                        columnNumber: 9
                    }, this)
                ]
            }, void 0, true, {
                fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
                lineNumber: 76,
                columnNumber: 7
            }, this)
        ]
    }, void 0, true, {
        fileName: "[project]/app/components/CreditMethods/CreditCard.tsx",
        lineNumber: 30,
        columnNumber: 5
    }, this);
}
_c = CreditCard;
const __TURBOPACK__default__export__ = CreditCard;
var _c;
__turbopack_context__.k.register(_c, "CreditCard");
if (typeof globalThis.$RefreshHelpers$ === 'object' && globalThis.$RefreshHelpers !== null) {
    __turbopack_context__.k.registerExports(__turbopack_context__.m, globalThis.$RefreshHelpers$);
}
}),"[project]/app/components/CreditMethods/CreditSlider.tsx [app-client] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "default",
    ()=>__TURBOPACK__default__export__
]);
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/next/dist/compiled/react/jsx-dev-runtime.js [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$swiper$2f$swiper$2d$react$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/node_modules/swiper/swiper-react.mjs [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$swiper$2f$modules$2f$index$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$locals$3e$__ = __turbopack_context__.i("[project]/node_modules/swiper/modules/index.mjs [app-client] (ecmascript) <locals>");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$swiper$2f$modules$2f$pagination$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$export__default__as__Pagination$3e$__ = __turbopack_context__.i("[project]/node_modules/swiper/modules/pagination.mjs [app-client] (ecmascript) <export default as Pagination>");
var __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$swiper$2f$modules$2f$a11y$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$export__default__as__A11y$3e$__ = __turbopack_context__.i("[project]/node_modules/swiper/modules/a11y.mjs [app-client] (ecmascript) <export default as A11y>");
var __TURBOPACK__imported__module__$5b$project$5d2f$app$2f$components$2f$CreditMethods$2f$CreditCard$2e$tsx__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/app/components/CreditMethods/CreditCard.tsx [app-client] (ecmascript)");
var __TURBOPACK__imported__module__$5b$project$5d2f$app$2f$constants$2f$creditMethods$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__ = __turbopack_context__.i("[project]/app/constants/creditMethods.ts [app-client] (ecmascript)");
"use client";
;
;
;
;
;
;
;
;
function CreditSlider() {
    return /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])("div", {
        className: "credit-slider w-full",
        children: /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$swiper$2f$swiper$2d$react$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__["Swiper"], {
            dir: "rtl",
            modules: [
                __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$swiper$2f$modules$2f$pagination$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$export__default__as__Pagination$3e$__["Pagination"],
                __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$swiper$2f$modules$2f$a11y$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__$3c$export__default__as__A11y$3e$__["A11y"]
            ],
            centeredSlides: true,
            grabCursor: true,
            watchSlidesProgress: true,
            initialSlide: 1,
            slidesPerView: 1.4,
            spaceBetween: 12,
            speed: 450,
            pagination: {
                clickable: true,
                renderBullet: (index, className)=>`<span class="${className}">${index + 1}</span>`
            },
            breakpoints: {
                320: {
                    slidesPerView: 1.35,
                    spaceBetween: 10
                },
                375: {
                    slidesPerView: 1.45,
                    spaceBetween: 14
                },
                430: {
                    slidesPerView: 1.5,
                    spaceBetween: 16
                },
                640: {
                    slidesPerView: 1.8,
                    spaceBetween: 20
                },
                768: {
                    slidesPerView: 2.1,
                    spaceBetween: 24
                },
                1024: {
                    slidesPerView: 2.4,
                    spaceBetween: 28
                }
            },
            children: __TURBOPACK__imported__module__$5b$project$5d2f$app$2f$constants$2f$creditMethods$2e$ts__$5b$app$2d$client$5d$__$28$ecmascript$29$__["CREDIT_METHODS"].map((card)=>/*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$swiper$2f$swiper$2d$react$2e$mjs__$5b$app$2d$client$5d$__$28$ecmascript$29$__["SwiperSlide"], {
                    children: /*#__PURE__*/ (0, __TURBOPACK__imported__module__$5b$project$5d2f$node_modules$2f$next$2f$dist$2f$compiled$2f$react$2f$jsx$2d$dev$2d$runtime$2e$js__$5b$app$2d$client$5d$__$28$ecmascript$29$__["jsxDEV"])(__TURBOPACK__imported__module__$5b$project$5d2f$app$2f$components$2f$CreditMethods$2f$CreditCard$2e$tsx__$5b$app$2d$client$5d$__$28$ecmascript$29$__["default"], {
                        ...card
                    }, void 0, false, {
                        fileName: "[project]/app/components/CreditMethods/CreditSlider.tsx",
                        lineNumber: 60,
                        columnNumber: 13
                    }, this)
                }, card.id, false, {
                    fileName: "[project]/app/components/CreditMethods/CreditSlider.tsx",
                    lineNumber: 59,
                    columnNumber: 11
                }, this))
        }, void 0, false, {
            fileName: "[project]/app/components/CreditMethods/CreditSlider.tsx",
            lineNumber: 16,
            columnNumber: 7
        }, this)
    }, void 0, false, {
        fileName: "[project]/app/components/CreditMethods/CreditSlider.tsx",
        lineNumber: 15,
        columnNumber: 5
    }, this);
}
_c = CreditSlider;
const __TURBOPACK__default__export__ = CreditSlider;
var _c;
__turbopack_context__.k.register(_c, "CreditSlider");
if (typeof globalThis.$RefreshHelpers$ === 'object' && globalThis.$RefreshHelpers !== null) {
    __turbopack_context__.k.registerExports(__turbopack_context__.m, globalThis.$RefreshHelpers$);
}
}),"[project]/app/constants/creditMethods.ts [app-client] (ecmascript)",((__turbopack_context__) => {


__turbopack_context__.s([
    "CREDIT_METHODS",
    ()=>CREDIT_METHODS
]);
const CREDIT_METHODS = [
    {
        id: 1,
        image: "/assets/images/image 4.png",
        title: "اعتبار خرید به پشتوانه سرمایه گذاری",
        description: "اعتبار بکار، رشد و توسعه برداشت کن",
        features: [
            "استفاده از ظرفیت دارایی",
            "حفظ ظرفیت سرمایه گذاری",
            "اعتبار متناسب با پشتوانه"
        ],
        buttonText: "وام با پشتوانه محصول"
    },
    {
        id: 2,
        image: "/assets/images/image 5.png",
        title: "اعتبار خرید به پشتوانه محصول",
        description: "حاصل کشت شما، ضامن شما",
        features: [
            "تبدیل ظرفیت تولید به اعتبار",
            "اتکا به ارزش محصول",
            "ارزیابی محصول"
        ],
        buttonText: "وام با پشتوانه محصول"
    },
    {
        id: 3,
        image: "/assets/images/image 2.png",
        title: "اعتبار خرید به پشتوانه کشت مشارکتی",
        description: "با هم رشد میکنیم",
        features: [
            "مشارکت در فرآیند تولید",
            "تامین منابع از طریق مشارکت",
            "تعریف تعهدات طرفین"
        ],
        buttonText: "وام با پشتوانه محصول"
    },
    {
        id: 4,
        image: "/assets/images/image 18.png",
        title: "اعتبار خرید به پشتوانه رتبه بانکی",
        description: "بذر توسعه رو با اعتبار بکار",
        features: [
            "ساختار مشخص بازپرداخت",
            "استفاده از ظرفیت شبکه بانکی",
            "تکیه بر اعتبار و توان مالی"
        ],
        buttonText: "وام با پشتوانه محصول",
        rotateImage: true
    }
];
if (typeof globalThis.$RefreshHelpers$ === 'object' && globalThis.$RefreshHelpers !== null) {
    __turbopack_context__.k.registerExports(__turbopack_context__.m, globalThis.$RefreshHelpers$);
}
})]);})()

//# sourceMappingURL=app_16ex0ariq61q5._.js.map