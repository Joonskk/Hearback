import { signIn } from "@/auth";

export function SignInButton({
  label,
  className,
}: {
  label: string;
  className: string;
}) {
  return (
    <form
      action={async () => {
        "use server";
        await signIn("google", { redirectTo: "/" });
      }}
    >
      <button type="submit" className={`${className} cursor-pointer`}>
        {label}
      </button>
    </form>
  );
}
