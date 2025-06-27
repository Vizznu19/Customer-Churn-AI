// TODO: Update these imports if you add the community packages or as per your version
// import { CSVLoader } from "langchain/document_loaders/fs/csv";
// import { RecursiveCharacterTextSplitter } from "langchain/text_splitter";
// import { OpenAIEmbeddings } from "langchain/embeddings/openai";
// import { MemoryVectorStore } from "langchain/vectorstores/memory";
// import { RetrievalQAChain } from "langchain/chains";

class ChatbotService {
  async sendMessage(message: string): Promise<string> {
    try {
      const response = await fetch('http://localhost:5000/api/chatbot', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
      });
      const data = await response.json();
      return data.response || "Sorry, I couldn't process your request.";
    } catch (e) {
      return "Sorry, I couldn't process your request.";
    }
  }
}

export default new ChatbotService(); 