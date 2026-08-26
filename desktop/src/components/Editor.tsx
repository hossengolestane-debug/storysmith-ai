import { useEffect } from "react";
import { EditorContent, useEditor } from "@tiptap/react";
import StarterKit from "@tiptap/starter-kit";
import Underline from "@tiptap/extension-underline";
import Placeholder from "@tiptap/extension-placeholder";
import CharacterCount from "@tiptap/extension-character-count";
import Highlight from "@tiptap/extension-highlight";

type Props = {
  content: string;
  rtl: boolean;
  placeholder: string;
  onChange: (html: string) => void;
  onReady?: (getSelection: () => string) => void;
};

export function ManuscriptEditor({ content, rtl, placeholder, onChange, onReady }: Props) {
  const editor = useEditor({
    extensions: [
      StarterKit.configure({ heading: { levels: [1, 2, 3] } }),
      Underline,
      Highlight,
      Placeholder.configure({ placeholder }),
      CharacterCount,
    ],
    content: content || "<p></p>",
    editorProps: { attributes: { spellcheck: "true" } },
    onUpdate: ({ editor: ed }) => onChange(ed.getHTML()),
  });

  useEffect(() => {
    if (!editor) return;
    const current = editor.getHTML();
    if (content && content !== current && !editor.isFocused) {
      editor.commands.setContent(content, false);
    }
  }, [content, editor]);

  useEffect(() => {
    if (!editor || !onReady) return;
    onReady(() => editor.state.doc.textBetween(editor.state.selection.from, editor.state.selection.to, " "));
  }, [editor, onReady]);

  if (!editor) return null;

  return (
    <div className="editor-wrap">
      <div className="editor-toolbar">
        <button className="btn btn-sm" onClick={() => editor.chain().focus().toggleBold().run()}>Bold</button>
        <button className="btn btn-sm" onClick={() => editor.chain().focus().toggleItalic().run()}>Italic</button>
        <button className="btn btn-sm" onClick={() => editor.chain().focus().toggleUnderline().run()}>Underline</button>
        <button className="btn btn-sm" onClick={() => editor.chain().focus().toggleHeading({ level: 2 }).run()}>Heading</button>
        <button className="btn btn-sm" onClick={() => editor.chain().focus().setHorizontalRule().run()}>Scene break</button>
        <button className="btn btn-sm" onClick={() => editor.chain().focus().toggleBulletList().run()}>List</button>
        <button className="btn btn-sm" onClick={() => editor.chain().focus().toggleHighlight().run()}>Highlight</button>
      </div>
      <div className="manuscript" dir={rtl ? "rtl" : "ltr"}>
        <EditorContent editor={editor} />
      </div>
    </div>
  );
}

export function findReplace(html: string, find: string, replace: string, all: boolean): string {
  if (!find) return html;
  if (all) return html.split(find).join(replace);
  return html.replace(find, replace);
}
