import ContactHeader from "./ContactHeader";
import ContactBackground from "./ContactBackground";
import ContactForm from "./ContactForm";

function ContactSection() {
  return (
    <section
      dir="rtl"
      className="@container relative mx-auto w-full max-w-[640px] overflow-hidden bg-white pb-[clamp(28px,8cqw,48px)] pt-[clamp(24px,6vw,48px)]"
    >
      {/* Header */}
      <ContactHeader />

      {/* Form Container */}
      <div className="relative mt-[clamp(24px,7cqw,44px)] px-[clamp(20px,6.5cqw,42px)] py-[clamp(18px,5cqw,32px)]">
        {/* Decorative Images */}
        <ContactBackground />

        {/* Form */}
        <ContactForm />
      </div>
    </section>
  );
}

export default ContactSection;
