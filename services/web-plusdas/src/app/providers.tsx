import { ReactNode } from "react";
import { QueryClientProvider } from "@tanstack/react-query";
import { Toaster } from "@/components/ui/toaster";
import { TooltipProvider } from "@/components/ui/tooltip";
import { AuthProvider } from "@/shared/contexts/auth";
import { NotesSidebarProvider } from "@/shared/contexts/NotesSidebarContext";
import { ThemeProvider } from "@/shared/components/ThemeProvider";
import { createQueryClient } from "./queryClient";

const queryClient = createQueryClient();

// App-wide providers and toasters, outermost first.
export const AppProviders = ({ children }: { children: ReactNode }) => (
  <QueryClientProvider client={queryClient}>
    <TooltipProvider>
      <ThemeProvider defaultTheme="dark" storageKey="vite-ui-theme">
        <AuthProvider>
          <NotesSidebarProvider>
            <Toaster />
            {children}
          </NotesSidebarProvider>
        </AuthProvider>
      </ThemeProvider>
    </TooltipProvider>
  </QueryClientProvider>
);
