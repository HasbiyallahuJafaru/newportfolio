import { Nav } from "@/components/Nav";
import { Town } from "@/components/Town";
import { About } from "@/components/About";
import { Services } from "@/components/Services";
import { Testimonials } from "@/components/Testimonials";
import { Pricing } from "@/components/Pricing";
import { Contact } from "@/components/Contact";
import { Footer } from "@/components/Footer";
import { StructuredData } from "@/components/StructuredData";

export default function Home() {
  return (
    <>
      <Nav />
      <main>
        <Town />
        <Services />
        <Testimonials />
        <Pricing />
        <About />
        <Contact />
      </main>
      <Footer />
      <StructuredData />
    </>
  );
}
