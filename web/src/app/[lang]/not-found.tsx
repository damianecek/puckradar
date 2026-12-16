import Link from "next/link";
import en from "@/i18n/en";

// not-found receives no params; the language switcher in the header still works.
export default function NotFound() {
  return (
    <section>
      <h1>{en.notFoundTitle}</h1>
      <p>{en.notFoundText}</p>
      <p>
        <Link href="/sk">Úvodná stránka</Link> · <Link href="/en">{en.backHome}</Link>
      </p>
    </section>
  );
}
