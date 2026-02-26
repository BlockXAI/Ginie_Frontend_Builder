import type { WebSocketMessage, WebSocketHandlers, Message } from "./chat-types";

// Debounce timer for file list refresh
let fileRefreshTimer: ReturnType<typeof setTimeout> | null = null;
let pendingFileRefresh = false;

/**
 * Debounced file list refresh to prevent excessive API calls
 * when multiple files are created rapidly
 */
function debouncedFileRefresh(fetchFn: () => void, delay: number = 500) {
  pendingFileRefresh = true;

  if (fileRefreshTimer) {
    clearTimeout(fileRefreshTimer);
  }

  fileRefreshTimer = setTimeout(() => {
    if (pendingFileRefresh) {
      fetchFn();
      pendingFileRefresh = false;
    }
    fileRefreshTimer = null;
  }, delay);
}

/**
 * Handles incoming WebSocket messages for the chat
 * Processes different event types and updates UI state accordingly
 */
export function handleWebSocketMessage(
  event: MessageEvent,
  handlers: WebSocketHandlers,
) {
  try {
    const data: WebSocketMessage = JSON.parse(event.data);
    console.log("Received WebSocket message:", data);

    const isVercelUrl = (url: unknown): url is string =>
      typeof url === "string" && url.includes("vercel.app");

    // Handle tool start events - show temporary tool card
    if (data.e === "tool_started") {
      const toolName = (data.tool_name as string) || "Unknown Tool";
      handlers.setCurrentTool({
        name: toolName,
        status: "running",
      });

      // Add tool to the last assistant message's tool_calls
      handlers.setMessages((prev) => {
        if (prev.length === 0) return prev;

        const lastMsg = prev[prev.length - 1];
        if (lastMsg.role === "assistant") {
          const newToolCall = {
            name: toolName,
            status: "running" as const,
          };

          return [
            ...prev.slice(0, -1),
            {
              ...lastMsg,
              tool_calls: [...(lastMsg.tool_calls || []), newToolCall],
            },
          ];
        }

        // If last message isn't assistant, create a new one
        return [
          ...prev,
          {
            id: Date.now().toString() + "-assistant",
            role: "assistant" as const,
            content: "",
            created_at: new Date().toISOString(),
            event_type: "tool_started",
            tool_calls: [
              {
                name: toolName,
                status: "running" as const,
              },
            ],
          },
        ];
      });

      return;
    }

    // Handle GitHub export success to display repo URL
    if (data.e === "github_export_success") {
      console.log("🐙 GitHub export successful:", data.github_repo_url);

      if (handlers.setGithubRepoUrl && data.github_repo_url) {
        handlers.setGithubRepoUrl(data.github_repo_url as string);
      }

      return;
    }

    // Handle tool end events - show output briefly then hide
    if (data.e === "tool_completed") {
      const toolName =
        (data.tool_name as string) || handlers.currentTool?.name || "Tool";
      const toolOutput = data.tool_output || "Completed";

      handlers.setCurrentTool({
        name: toolName,
        status: "completed",
        output:
          typeof toolOutput === "string"
            ? toolOutput.substring(0, 200)
            : JSON.stringify(toolOutput).substring(0, 200),
      });

      // Update the tool status in messages
      handlers.setMessages((prev) => {
        return prev.map((msg) => {
          if (msg.role === "assistant" && msg.tool_calls) {
            return {
              ...msg,
              tool_calls: msg.tool_calls.map((tool) =>
                tool.name === toolName && tool.status === "running"
                  ? {
                      ...tool,
                      status: "success" as const,
                      output:
                        typeof toolOutput === "string"
                          ? toolOutput
                          : JSON.stringify(toolOutput),
                    }
                  : tool,
              ),
            };
          }
          return msg;
        });
      });

      // Hide after 2 seconds
      setTimeout(() => {
        handlers.setCurrentTool(null);
      }, 2000);

      return;
    }

    // Check if building has started
    if (data.e === "builder_started" || data.e === "workflow_started") {
      handlers.setIsBuilding(true);
    }

    // Check if preview URL is received from server_started event
    if (data.e === "server_started" && data.preview_url) {
      console.log("🎯 Preview URL received:", data.preview_url);
      handlers.setIsBuilding(false);
      handlers.pollUrlUntilReady(data.preview_url);
    }

    // Check if app URL is received - start health check
    if (data.url) {
      if (isVercelUrl(data.url)) {
        handlers.setIsBuilding(false);
        handlers.setVercelUrl?.(data.url);
      } else {
        handlers.setIsBuilding(false);
        handlers.pollUrlUntilReady(data.url);
      }
    }

    // Check if workflow completed
    if (data.e === "completed" || data.e === "workflow_completed") {
      handlers.setIsBuilding(false);
      handlers.setCurrentTool(null);
      handlers.setIsLoading?.(false);

      // Use vercel_url as preview fallback when no local preview was set
      if (isVercelUrl(data.vercel_url) && handlers.setVercelUrl) {
        handlers.setVercelUrl(data.vercel_url as string);
      }

      // Refresh user data to update token count
      const updatedUser = localStorage.getItem("user_data");
      if (updatedUser) {
        handlers.setUserData(JSON.parse(updatedUser));
      }
    }

    // Handle initial message history
    if (data.type === "history" && data.messages) {
      console.log(
        "Received message history:",
        data.messages.length,
        "messages",
      );
      console.log("Full history data:", data);
      console.log("App URL in data:", data.app_url);
      const consolidatedMessages = handlers.consolidateMessages(data.messages);
      console.log(
        "Consolidated to:",
        consolidatedMessages.length,
        "messages",
      );
      handlers.setMessages(consolidatedMessages);

      // Set app URL if it exists - skip health check for restored URLs
      if (data.app_url) {
        if (isVercelUrl(data.app_url)) {
          handlers.setVercelUrl?.(data.app_url);
        } else {
          console.log(
            "Setting app URL directly (no health check for restored URL):",
            data.app_url,
          );
          handlers.setAppUrl(data.app_url);
        }
      } else if (isVercelUrl(data.vercel_url)) {
        // Fallback: use vercel_url when app_url is not set
        console.log("Using vercel_url as fallback:", data.vercel_url);
        handlers.setVercelUrl?.(data.vercel_url as string);
      } else {
        console.log("No app_url or vercel_url found in history data");
      }

      return;
    }

    // Handle errors
    if (data.type === "error" || data.e === "error") {
      handlers.setError((data.message as string) || "An error occurred");
    }

    // Handle rate limit errors with user-friendly message
    if (data.e === "rate_limit_error") {
      const retryDelay = (data.retry_delay as number) || 60;
      const message = (data.message as string) || `API rate limit reached. Please wait ${retryDelay} seconds and try again.`;

      const rateLimitMsg: Message = {
        id: Date.now().toString() + "-rate-limit",
        role: "assistant",
        content: `⏳ **Rate Limit Reached**\n\n${message}\n\n💡 **Tips:**\n- Wait ${Math.ceil(retryDelay)} seconds before trying again\n- Consider upgrading your API plan for higher limits\n- Try breaking complex requests into smaller parts`,
        created_at: new Date().toISOString(),
        event_type: "rate_limit_error",
      };

      handlers.setMessages((prev) => [...prev, rateLimitMsg]);
      handlers.setError(`Rate limit: Please wait ${Math.ceil(retryDelay)}s`);
      handlers.setIsLoading?.(false);
      return;
    }

    // Handle fatal errors
    if (data.e === "fatal_error") {
      const message = (data.message as string) || "A fatal error occurred";

      const fatalMsg: Message = {
        id: Date.now().toString() + "-fatal",
        role: "assistant",
        content: `🚫 **Fatal Error**\n\n${message}\n\nPlease check your API key configuration or contact support.`,
        created_at: new Date().toISOString(),
        event_type: "fatal_error",
      };

      handlers.setMessages((prev) => [...prev, fatalMsg]);
      handlers.setError(message);
      handlers.setIsLoading?.(false);
      return;
    }

    // Handle token status updates
    if (data.type === "token_update" || data.tokens_remaining !== undefined) {
      console.log("Token update received:", data.tokens_remaining);
      const user = JSON.parse(localStorage.getItem("user_data") || "{}");
      user.tokens_remaining = data.tokens_remaining;
      if (data.reset_in_hours !== undefined) {
        user.reset_in_hours = data.reset_in_hours;
      }
      localStorage.setItem("user_data", JSON.stringify(user));
      handlers.setUserData(user);
      console.log("User data updated:", user);
    }

    // Handle thinking content
    if (data.e === "thinking") {
      handlers.setMessages((prev) => {
        const lastMsg = prev[prev.length - 1];

        // Handle message that could be string or array
        let newContent = data.message || data.content;
        if (Array.isArray(newContent)) {
          // If message is an array, extract text from it (e.g., LLM content blocks)
          newContent = newContent
            .map((item: any) => {
              if (typeof item === "string") return item;
              if (item.text) return item.text;
              if (item.type === "text" && item.text) return item.text;
              return JSON.stringify(item);
            })
            .join("\n");
        }
        newContent = String(newContent); // Ensure it's a string
        const formatted = data.formatted as string | undefined;

        // Check if the new content looks like JSON (starts with { or contains ```json)
        const looksLikeJson =
          newContent.trim().startsWith("{") ||
          newContent.includes("```json") ||
          newContent.includes('"plan"') ||
          newContent.includes('"application_overview"');

        if (lastMsg?.role === "assistant") {
          // If new content is JSON-like, separate it with double newline for better parsing
          const separator = looksLikeJson ? "\n\n" : "\n";

          // Append thinking to existing assistant message
          return [
            ...prev.slice(0, -1),
            {
              ...lastMsg,
              content: lastMsg.content + separator + newContent,
              formatted: formatted || lastMsg.formatted,
            },
          ];
        }

        // Create new assistant message
        return [
          ...prev,
          {
            id: Date.now().toString() + "-assistant",
            role: "assistant" as const,
            content: newContent,
            formatted: formatted,
            created_at: new Date().toISOString(),
            event_type: data.e,
          },
        ];
      });
      return;
    }

    // Handle prompt enhancement events
    if (data.e === "prompt_enhancer_started" || data.e === "prompt_enhancer_status") {
      const message = data.message || "Enhancing your prompt...";

      handlers.setMessages((prev) => {
        const lastMsg = prev[prev.length - 1];

        if (lastMsg && lastMsg.role === "assistant" && lastMsg.event_type === "prompt_enhancing") {
          return [
            ...prev.slice(0, -1),
            {
              ...lastMsg,
              content: message,
            },
          ];
        }

        return [
          ...prev,
          {
            id: Date.now().toString() + "-prompt-enhancer",
            role: "assistant" as const,
            content: message,
            created_at: new Date().toISOString(),
            event_type: "prompt_enhancing",
          },
        ];
      });

      return;
    }

    // Handle prompt enhancement completion
    if (data.e === "prompt_enhanced") {
      const message = data.message || "✅ Detailed specification created!";
      const enhancedPrompt = data.enhanced_prompt;
      const originalLength = Number(data.original_length || 0);
      const enhancedLength = Number(data.enhanced_length || 0);

      const expansionRatio = originalLength > 0 ? (enhancedLength / originalLength).toFixed(1) : "N/A";

      handlers.setMessages((prev) => {
        const lastMsg = prev[prev.length - 1];

        if (lastMsg && lastMsg.role === "assistant" && lastMsg.event_type === "prompt_enhancing") {
          return [
            ...prev.slice(0, -1),
            {
              ...lastMsg,
              content: `${message}\n\n📊 Enhancement: ${originalLength} → ${enhancedLength} characters (${expansionRatio}x expansion)`,
              event_type: "prompt_enhanced",
            },
          ];
        }

        return prev;
      });

      return;
    }

    // Handle prompt enhancement fallback
    if (data.e === "prompt_enhancer_fallback") {
      const message = data.message || "Using original prompt";

      handlers.setMessages((prev) => {
        const lastMsg = prev[prev.length - 1];

        if (lastMsg && lastMsg.role === "assistant" && lastMsg.event_type === "prompt_enhancing") {
          return [
            ...prev.slice(0, -1),
            {
              ...lastMsg,
              content: message,
              event_type: "prompt_fallback",
            },
          ];
        }

        return prev;
      });

      return;
    }

    // Handle planner complete (with formatted plan)
    if (data.e === "planner_complete") {
      const planContent = data.content || data.plan;
      const formatted = data.formatted as string | undefined;
      const messageContent = data.message || "Planning completed";

      handlers.setMessages((prev) => [
        ...prev,
        {
          id: Date.now().toString() + "-plan",
          role: "assistant" as const,
          content:
            typeof planContent === "object"
              ? JSON.stringify(planContent, null, 2)
              : String(planContent),
          formatted: formatted,
          created_at: new Date().toISOString(),
          event_type: "planner_complete",
        },
      ]);
      return;
    }

    // Handle file creation/storage events for live file viewing
    if (data.e === "file_created" || data.e === "file_stored") {
      console.log("📁 File created/stored:", data.file_path);

      // Use debounced refresh to prevent excessive API calls when many files are created rapidly
      if (handlers.fetchProjectFiles) {
        debouncedFileRefresh(handlers.fetchProjectFiles, 800);
      }

      return;
    }

    // Handle deployment success to display Vercel URL
    if (data.e === "deployment_success") {
      console.log("🚀 Deployment successful:", data.vercel_url);

      handlers.setIsLoading?.(false);

      // Store Vercel URL for display
      if (handlers.setVercelUrl && data.vercel_url) {
        handlers.setVercelUrl(data.vercel_url as string);
      }

      return;
    }

    // ==================== Smart Contract / EVI Pipeline Events ====================

    // Handle pipeline started - creates the deployment progress card
    if (data.e === "pipeline_started") {
      const pipelineType = (data.type as string) || "contract_deployment";
      const stages = (data.stages as string[]) || ["generate", "compile", "deploy", "verify"];
      const network = (data.network as string) || "basecamp";
      const gameType = data.game_type as string | undefined;

      const title = gameType
        ? `🎮 Deploying ${gameType} Game`
        : `🚀 Smart Contract Deployment`;

      const stageLabels: Record<string, string> = {
        generate: "📝 Generating Code",
        compile: "⚙️ Compiling",
        deploy: "📦 Deploying",
        verify: "🔍 Verifying",
        audit: "🔒 Security Audit",
        compliance: "📋 Compliance Check"
      };

      // Create pipeline progress message
      const pipelineContent = `**${title}**\n\n` +
        `**Network:** ${network}\n\n` +
        `**Pipeline Status:**\n` +
        stages.map((s: string) => `○ ${stageLabels[s] || s}`).join("\n");

      const newMessage: Message = {
        id: Date.now().toString() + "-pipeline",
        role: "assistant",
        content: pipelineContent,
        created_at: new Date().toISOString(),
        event_type: "pipeline_progress",
        pipeline_data: {
          type: pipelineType,
          stages,
          current_stage: (data.current_stage as string) || stages[0],
          network,
          game_type: gameType,
          completed_stages: []
        }
      };

      handlers.setMessages((prev) => [...prev, newMessage]);
      return;
    }

    // Handle pipeline stage updates
    if (data.e === "pipeline_stage") {
      const stage = data.stage as string;
      const status = data.status as string; // "running" | "completed" | "failed"
      const message = (data.message as string) || "";

      handlers.setMessages((prev) => {
        // Find the pipeline progress message
        const pipelineIdx = prev.findIndex(m => m.event_type === "pipeline_progress");
        if (pipelineIdx === -1) {
          // No pipeline message, create a simple log
          const fallbackMsg: Message = {
            id: Date.now().toString() + "-stage",
            role: "assistant",
            content: message,
            created_at: new Date().toISOString(),
            event_type: "pipeline_stage",
          };
          return [...prev, fallbackMsg];
        }

        const pipelineMsg = prev[pipelineIdx];
        const pipelineData = pipelineMsg.pipeline_data;
        if (!pipelineData) {
          return prev;
        }

        const stages = pipelineData.stages || [];
        const completedStages = [...(pipelineData.completed_stages || [])];

        if (status === "completed" && !completedStages.includes(stage)) {
          completedStages.push(stage);
        }

        const stageLabels: Record<string, string> = {
          generate: "📝 Generating Code",
          compile: "⚙️ Compiling",
          deploy: "📦 Deploying",
          verify: "🔍 Verifying",
          audit: "🔒 Security Audit",
          compliance: "📋 Compliance Check"
        };

        const stageIcons: Record<string, string> = {
          completed: "✅",
          running: "🔄",
          pending: "○",
          failed: "❌"
        };

        // Rebuild pipeline content with updated status
        const title = pipelineData.game_type
          ? `🎮 Deploying ${pipelineData.game_type} Game`
          : `🚀 Smart Contract Deployment`;

        const stageLines = stages.map((s: string) => {
          let icon = stageIcons.pending;
          if (completedStages.includes(s)) {
            icon = stageIcons.completed;
          } else if (s === stage && status === "running") {
            icon = stageIcons.running;
          } else if (s === stage && status === "failed") {
            icon = stageIcons.failed;
          }
          return `${icon} ${stageLabels[s] || s}`;
        });

        const pipelineContent = `**${title}**\n\n` +
          `**Network:** ${pipelineData.network}\n\n` +
          `**Pipeline Status:**\n` +
          stageLines.join("\n") +
          (message ? `\n\n_${message}_` : "");

        const updatedMsg: Message = {
          ...pipelineMsg,
          content: pipelineContent,
          pipeline_data: {
            ...pipelineData,
            current_stage: stage,
            completed_stages: completedStages
          }
        };

        return [
          ...prev.slice(0, pipelineIdx),
          updatedMsg,
          ...prev.slice(pipelineIdx + 1)
        ];
      });
      return;
    }

    // Handle pipeline completion with contract details
    if (data.e === "pipeline_complete" || data.e === "contract_deployed") {
      const address = (data.contract_address || data.address) as string;
      const explorerUrl = data.explorer_url as string;
      const network = (data.network as string) || "basecamp";
      const gameType = data.game_type as string | undefined;

      const title = gameType
        ? `✅ ${gameType} Game Deployed!`
        : `✅ Contract Deployed!`;

      const successContent = `**${title}**\n\n` +
        `📍 **Address:**\n\`${address}\`\n\n` +
        `🌐 **Network:** ${network}\n\n` +
        `🔗 **Explorer:** [View Contract](${explorerUrl})`;

      const deployedMsg: Message = {
        id: Date.now().toString() + "-deployed",
        role: "assistant",
        content: successContent,
        created_at: new Date().toISOString(),
        event_type: "contract_deployed",
        contract_data: {
          address,
          explorer_url: explorerUrl,
          network,
          game_type: gameType
        }
      };

      handlers.setMessages((prev) => [...prev, deployedMsg]);
      return;
    }

    // Handle pipeline logs (streaming)
    if (data.e === "pipeline_log" || data.e === "contract_log") {
      const logMsg = (data.message || data.log || "") as string;
      const level = (data.level || "info") as string;

      // Skip debug logs
      if (level === "debug") return;

      // Append to existing log message or create new one
      handlers.setMessages((prev) => {
        const lastMsg = prev[prev.length - 1];

        // If last message is a log, append to it
        if (lastMsg?.event_type === "pipeline_log") {
          const existingLogs = lastMsg.content.split("\n");
          // Keep only last 10 log lines to avoid overflow
          const newLogs = [...existingLogs, logMsg].slice(-10);

          const updatedLogMsg: Message = {
            ...lastMsg,
            content: newLogs.join("\n"),
          };

          return [...prev.slice(0, -1), updatedLogMsg];
        }

        // Create new log message
        const newLogMsg: Message = {
          id: Date.now().toString() + "-log",
          role: "assistant",
          content: logMsg,
          created_at: new Date().toISOString(),
          event_type: "pipeline_log",
        };

        return [...prev, newLogMsg];
      });
      return;
    }

    // Handle contract deployment/pipeline failure
    if (data.e === "contract_failed" || data.e === "contract_deploy_failed" || data.e === "contract_deploy_error") {
      const error = (data.error || data.message || "Contract deployment failed") as string;

      const errorMsg: Message = {
        id: Date.now().toString() + "-error",
        role: "assistant",
        content: `❌ **Deployment Failed**\n\n${error}`,
        created_at: new Date().toISOString(),
        event_type: "pipeline_error",
      };

      handlers.setMessages((prev) => [...prev, errorMsg]);
      handlers.setError(`Contract error: ${error}`);
      return;
    }
  } catch (err) {
    console.error("Failed to parse WebSocket message:", err);
  }
}

/**
 * Creates WebSocket connection handlers
 */
export function createWebSocketHandlers(
  chatId: string,
  onConnected: () => void,
  onDisconnected: () => void,
  onError: (error: Event) => void,
  onMessage: (event: MessageEvent) => void,
) {
  return {
    onopen: () => {
      console.log("WebSocket connected for chat:", chatId);
      onConnected();
    },
    onerror: (error: Event) => {
      onError(error);
    },
    onmessage: (event: MessageEvent) => {
      onMessage(event);
    },
    onclose: (event: CloseEvent) => {
      console.log(
        "⛔ WebSocket disconnected, code:",
        event.code,
        "reason:",
        event.reason,
      );
      onDisconnected();
    },
  };
}
