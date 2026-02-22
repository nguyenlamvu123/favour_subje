import os
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import PyPDFLoader
# Các import mới thay thế cho RetrievalQA
from langchain_classic.chains import create_retrieval_chain
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate

MODEL_NAME = "qwen2.5-coder:0.5b"


def setup_rag_new(file_path):
    loader = PyPDFLoader(file_path)
    docs = loader.load()
    splits = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50).split_documents(docs)

    vectorstore = Chroma.from_documents(
        documents=splits,
        embedding=OllamaEmbeddings(model=MODEL_NAME),
        persist_directory="./db_local"
    )
    return vectorstore.as_retriever()


def ask_ai_new(retriever, question):
    llm = ChatOllama(model=MODEL_NAME, temperature=0)

    # Tạo Prompt Template chuẩn
    system_prompt = (
        "Sử dụng các đoạn văn bản sau để trả lời câu hỏi. "
        "Nếu không biết, hãy nói không biết, đừng tự bịa ra câu trả lời.\n\n"
        "{context}"
    )
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", "{input}"),
    ])

    # Tạo chuỗi xử lý tài liệu và chuỗi retrieval
    question_answer_chain = create_stuff_documents_chain(llm, prompt)
    rag_chain = create_retrieval_chain(retriever, question_answer_chain)

    return rag_chain.invoke({"input": question})



if __name__ == "__main__":
    # Thay 'tailieu.pdf' bằng file của bạn
    if os.path.exists("storybygemini.pdf"):
        retriever = setup_rag_new("storybygemini.pdf")
        query = "Tóm tắt nội dung chính của tài liệu này giúp tôi."
        response = ask_ai_new(retriever, query)
        print(f"\n🤖 AI trả lời: {response['answer']}")
    else:
        print("Vui lòng để file 'storybygemini.pdf' cùng thư mục với script.")
