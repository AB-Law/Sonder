/** A plain link under a form, big enough to tap. */
export function TextLink(props: {
  href: string;
  label: string;
  newTab?: boolean;
}) {
  const { href, label, newTab = false } = props;
  return (
    <a
      href={href}
      target={newTab ? "_blank" : undefined}
      className="flex min-h-11 items-center justify-self-start font-semibold text-accent underline"
    >
      {label}
    </a>
  );
}
