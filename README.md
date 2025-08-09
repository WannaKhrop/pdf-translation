# 🌍📄 PDF Translation App (LLM-powered)

## 📚 Overview

This application enables **high-quality translation** of PDF documents using **Large Language Models (LLMs)**, while preserving:

- Original **text structure**
- General **document layout**
- All **images and graphics**

It’s ideal for businesses, researchers, and individuals who need **fast, accurate, and layout-preserving PDF translations**.

The app also comes with a **Streamlit-based UI** for easy document upload, translation, and download.

---

## ✨ Key Features

- 🧠 **LLM-powered Translation** – Accurate, context-aware translations.
- 🖋 **Preserve Layout** – Maintains formatting, fonts, and structure.
- 🖼 **Image Retention** – All images remain untouched in the output.
- ⚡ **Batch Processing** – Translate multi-page PDFs quickly.
- 🌐 **Multilingual Support** – Detects and translates from multiple languages.
- 🎛 **User-friendly UI** – Built with [Streamlit](https://streamlit.io).

---

## 📸📝 Example

An example translation (original vs translated PDF) is available in the `media/` folder.

---

## 🛠 How to Run

### 1. Install Dependencies

Install [Poetry](https://python-poetry.org/docs/) if you don’t have it, then:

```bash
poetry install --no-root --without=dev
```

### 2. Run the Application

```bash
streamlit run app.py
```