import { AssistantChat } from "@/components/assistant/assistant-chat";
import { PageHeader } from "@/components/shared/misc";

export default function AssistantPage() {
  return (
    <>
      <PageHeader title="AI Assistant" description="Ask about your scores, ranking, predictions, matches or how to use Venture Bridge." />
      <AssistantChat />
    </>
  );
}
