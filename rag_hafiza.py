from langchain_community.document_loaders import PyPDFDirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import Chroma

klasor_yolu = "hisse"

loader = PyPDFDirectoryLoader(klasor_yolu)
sayfalar = loader.load()
print(f"Toplam {len(sayfalar)} sayfa veri okundu.")

text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
parcalar = text_splitter.split_documents(sayfalar)
print(f"Toplam {len(parcalar)} adet bilgi parçacığı oluşturuldu.")

embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")

vectordb = Chroma.from_documents(
    documents=parcalar,
    embedding=embeddings,
    persist_directory="./chroma_db/raporlar",
    collection_name="raporlar"
)
