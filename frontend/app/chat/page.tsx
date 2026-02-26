"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { chatApi, type UserData } from "@/api";
import {
  ChatNavbar,
  ChatInputBox,
  StatusBadge,
  PromotionBanner,
} from "@/components/chat";

export default function ChatPage() {
  const [input, setInput] = useState("");
  const [selectedModel, setSelectedModel] = useState("Gemini 2.5-pro");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");
  const [isAuthenticated, setIsAuthenticated] = useState(true);
  const [userData, setUserData] = useState<UserData | null>({
    id: 0,
    email: "anonymous@local",
    name: "Anonymous",
    tokens_remaining: 999,
  });
  const router = useRouter();

  useEffect(() => {
    // Authentication disabled
  }, [router]);

  const handleSignOut = () => {
    setIsAuthenticated(false);
    setUserData(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    setIsLoading(true);
    setError("");

    try {
      const response = await chatApi.createChat(input.trim(), selectedModel);
      router.push(`/chat/${response.chat_id}`);
    } catch (err) {
      console.error("Error creating chat:", err);
      setError("Failed to create chat. Please try again.");
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen w-full relative bg-black">
      <div
        className="absolute inset-0 z-0"
        style={{
          background:
            "radial-gradient(ellipse 80% 60% at 50% 0%, rgba(226, 232, 240, 0.15), transparent 70%), #000000",
        }}
      />

      <ChatNavbar
        isAuthenticated={isAuthenticated}
        userData={userData}
        onSignOut={handleSignOut}
      />

      <div className="relative z-10 min-h-[calc(100vh-60px)] flex flex-col items-center justify-center px-4">
        <StatusBadge />

        <div className="mb-12">
          <h1 className="text-5xl font-semibold text-white text-center tracking-tight">
            EVI
          </h1>
          <p className="text-center text-neutral-400 mt-4 text-lg">
            AI Blockchain Co-Pilot
          </p>
        </div>

        <div className="w-full max-w-2xl">
          <ChatInputBox
            input={input}
            isLoading={isLoading}
            onInputChange={setInput}
            onSubmit={handleSubmit}
            onModelChange={setSelectedModel}
          />

          {error && (
            <div className="mt-4 p-3 bg-red-500/10 border border-red-500/30 rounded-lg text-red-400 text-sm text-center">
              {error}
            </div>
          )}

          <div className="mt-6 text-center">
            <p className="text-sm text-white/50">
              The world's first AI Blockchain Co-Pilot. Deploy smart contracts with a simple conversation.
              <a href="#" className="text-blue-400 hover:text-blue-300 ml-2">
                Learn more
              </a>
            </p>
          </div>
        </div>

        <PromotionBanner />
      </div>
    </div>
  );
}
