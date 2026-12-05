import ContactSection from "../components/Contact/ContactSection";
import CreditMethods from "../components/CreditMethods/CreditMethods";
import Hero from "../components/Hero";
import Shop from "../components/shop/shop";

function HomePage() {
  return (
    <div>
      <Hero />
      <CreditMethods />
      <Shop />
      <ContactSection />
    </div>
  );
}

export default HomePage;
