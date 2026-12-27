/** A plain link under a form, big enough to tap. */
export function TextLink({ href, label }: { href: string; label: string }) {
  return (
    <a
      href={href}
      className="flex min-h-11 items-center justify-self-start font-semibold text-accent underline"
    >
      {label}
    </a>
  );
}
