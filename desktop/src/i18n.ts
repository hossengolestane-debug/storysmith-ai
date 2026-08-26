export const copy = {
  en: {
    app: "StorySmith",
    privacy: "Manuscript processed on this computer",
    myBooks: "My Books",
    newBook: "New Book",
    words: "words",
    chapters: "chapters",
    connected: "Ollama connected",
    notDetected: "Ollama not detected",
    refresh: "Refresh",
  },
  fa: {
    app: "استوری‌اسمیت",
    privacy: "دست‌نوشته روی همین رایانه پردازش می‌شود",
    myBooks: "کتاب‌های من",
    newBook: "کتاب تازه",
    words: "واژه",
    chapters: "فصل",
    connected: "اولاما متصل است",
    notDetected: "اولاما پیدا نشد",
    refresh: "تازه‌سازی",
  },
};

export type Lang = keyof typeof copy;
