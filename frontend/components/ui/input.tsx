import { cn } from "@/lib/utils";
import { forwardRef, type InputHTMLAttributes, type SelectHTMLAttributes } from "react";

export const Input = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={cn(
        "w-full rounded-lg border border-base-border bg-base-bg px-3 py-2 text-sm text-base-text",
        "placeholder:text-base-muted focus:outline-none focus:ring-2 focus:ring-accent/40 focus:border-accent/50",
        className
      )}
      {...props}
    />
  )
);
Input.displayName = "Input";

export const Select = forwardRef<HTMLSelectElement, SelectHTMLAttributes<HTMLSelectElement>>(
  ({ className, children, ...props }, ref) => (
    <select
      ref={ref}
      className={cn(
        "rounded-lg border border-base-border bg-base-bg px-3 py-2 text-sm text-base-text",
        "focus:outline-none focus:ring-2 focus:ring-accent/40 focus:border-accent/50",
        className
      )}
      {...props}
    >
      {children}
    </select>
  )
);
Select.displayName = "Select";
