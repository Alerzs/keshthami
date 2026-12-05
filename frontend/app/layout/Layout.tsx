import Header from "../components/Header";
import Footer from "../components/footer/Footer";
import { LayoutProps } from "../types/interface";

function Layout({ children }: LayoutProps) {
  return (
    <section className="flex min-h-screen flex-col">
      <Header />

      <main className="flex-1">{children}</main>

      <Footer />
    </section>
  );
}

export default Layout;
