import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ArrowUp, Plus, Paperclip } from "lucide-react";
import { useState } from "react";

interface ChatInputProps {
  input: string;
  wsConnected: boolean;
  isBuilding: boolean;
  onInputChange: (value: string) => void;
  onSubmit: (e: React.FormEvent) => void;
  onModelChange?: (model: string) => void;
  selectedModel?: string;
}

export function ChatInput({
  input,
  wsConnected,
  isBuilding,
  onInputChange,
  onSubmit,
  onModelChange,
  selectedModel: externalModel,
}: ChatInputProps) {
  const [localModel, setLocalModel] = useState(externalModel || "Gemini 2.5-pro");
  const currentModel = externalModel ?? localModel;

  const handleModelChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const model = e.target.value;
    setLocalModel(model);
    onModelChange?.(model);
  };
  return (
    <div className="border-t border-white/5 bg-black/40 backdrop-blur-md p-4">
      <form onSubmit={onSubmit}>
        <div className="bg-white/5 border border-white/10 rounded-lg p-3 hover:border-white/20 transition-colors">
          <div className="flex gap-3">
            <Input
              type="text"
              value={input}
              onChange={(e) => onInputChange(e.target.value)}
              placeholder="Type your message..."
              className="flex-1 border-0 bg-transparent text-white font-sans placeholder:text-white/40 focus-visible:ring-0"
              disabled={!wsConnected || isBuilding}
            />
            <div className="flex items-center gap-1">
              <select
                value={currentModel}
                onChange={handleModelChange}
                className="bg-transparent text-white text-xs px-2 py-1 hover:bg-white/10 rounded transition outline-none cursor-pointer [&>option]:bg-neutral-900 [&>option]:text-white"
              >
                <option value="Gemini 2.5-pro">Gemini 2.5 Pro</option>
                <option value="Gemini 2.5-flash">Gemini 2.5 Flash</option>
                <option value="Gemini 3-pro-preview">Gemini 3 Pro Preview</option>
                <option value="GPT-5">GPT-5</option>
                <option value="GPT-4o">GPT-4o</option>
                <option value="Claude 3">Claude 3</option>
              </select>
              <button
                type="button"
                className="p-2 hover:bg-white/10 rounded transition text-white/60 hover:text-white"
              >
                <Plus size={18} />
              </button>
              <button
                type="button"
                className="p-2 hover:bg-white/10 rounded transition text-white/60 hover:text-white"
              >
                <Paperclip size={18} />
              </button>
              <Button
                type="submit"
                disabled={!wsConnected || !input.trim() || isBuilding}
                size="icon"
                className="rounded-lg w-8 h-8 bg-white text-black hover:bg-slate-100"
              >
                <ArrowUp size={16} />
              </Button>
            </div>
          </div>
        </div>
      </form>
    </div>
  );
}
