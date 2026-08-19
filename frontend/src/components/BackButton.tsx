"use client";

type Props = {
  children: React.ReactNode;
  className?: string;
};

export function BackButton({ children, className }: Props) {
  return (
    <button
      type="button"
      className={className}
      onClick={() => {
        if (window.history.length > 1) {
          window.history.back();
        } else {
          window.location.href = "/";
        }
      }}
    >
      {children}
    </button>
  );
}
