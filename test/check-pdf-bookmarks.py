from pathlib import Path
from tempfile import TemporaryDirectory
import os
import subprocess

from pypdf import PdfReader, PdfWriter


repo = Path(__file__).resolve().parents[1]
env = os.environ.copy()
env["TEXINPUTS"] = f".:{repo}:" + env.get("TEXINPUTS", "")

with TemporaryDirectory(prefix="docref-bookmarks-") as tmp:
    work = Path(tmp)
    (work / "manual.tex").write_text(r"""\documentclass{article}
\usepackage[bookmarksnumbered]{hyperref}
\begin{document}
\pagenumbering{roman}\section{Opening}
\section*{Preface}\addcontentsline{toc}{section}{Preface}
\newpage\pagenumbering{arabic}\section{Useful heading}\label{sec:target}
\end{document}
""")
    (work / "case.tex").write_text(r"""\documentclass{article}
\ifdefined\HyperFirst\usepackage{hyperref}\fi
\usepackage{docref}
\usepackage{fontspec}
\ifdefined\HyperFirst\else\ifdefined\NoHyper\else\usepackage{hyperref}\fi\fi
\DocRefPDF{local}{manual.pdf}
\DocRefBookmark{local}{target}{Useful heading}
\DocRefBookmark{local}{opening}{Opening}
\DocRefBookmark{local}{preface}{Preface}
\DocRefBookmark{local}{missing}{Missing heading}
\DocRefBookmark{local}{direct}{Direct target}
\DocRefBookmark{local}{unicode}{عنوان فارسی}
\DocRefBookmark{local}{nested}{Nested heading}
\DocRefBookmark{local}{latin-digits}{Latin digits}
\DocRefBookmark{local}{persian-digits}{Persian digits}
\DocRefBookmark{local}{arabic-digits}{Arabic digits}
\DocRefBookmark{local}{no-separator}{۱۲۳abc}
\DocRefBookmark{local}{dup-different}{Duplicate different}
\DocRefBookmark{local}{dup-same}{Duplicate same}
\DocRefPDF{remote}{manual.pdf}[https://example.invalid/manual.pdf?lang=en&v=1]
\DocRefBookmark{remote}{target}{Useful heading}
\DocRefBookmark{remote}{direct}{Direct target}
\DocRefSource{legacy}{manual.aux}[https://example.invalid/manual.pdf]
\begin{document}
\ifdefined\NumericReference
\directlua{
 local original = pdfe.getfromarray
 pdfe.getfromarray = function(array, index)
   local kind, value, detail = original(array, index)
   if kind == 10 then return kind, detail, nil end
   return kind, value, detail
 end
}
\fi
\directlua{
 local registered, error_message = pcall(docref.register_bookmark, 'unregistered', 'x', 'X')
 assert(not registered and error_message:find('Register the PDF first', 1, true))
 docref.register_pdf('fragment', 'manual.pdf', 'https://example.invalid/manual.pdf?lang=en' .. string.char(35) .. 'old')
 docref.register_bookmark('fragment', 'target', 'Useful heading')
 local url, fragment = docref.link_target('fragment', 'target')
 assert(url == 'https://example.invalid/manual.pdf?lang=en' and fragment == 'nameddest=section.2')
 assert(docref.reference('local','target','number') == '2')
 assert(docref.reference('local','target','name') == 'Useful heading')
 assert(docref.reference('local','target','page') == '1')
 assert(docref.reference('local','opening','page') == 'i')
 assert(docref.reference('local','preface','name') == 'Preface')
 assert(docref.reference('local','preface','page') == 'i')
 assert(not pcall(docref.reference, 'local', 'preface', 'number'))
 assert(not pcall(docref.reference, 'local', 'missing', 'number'))
 assert(docref.reference('local','direct','number') == '3.2')
 assert(docref.reference('local','direct','page') == 'i')
 assert(docref.reference('local','unicode','name') == 'عنوان فارسی')
 assert(docref.reference('local','nested','page') == '1')
 for _, case in ipairs({
   {'latin-digits', '1.2.3', 'Latin digits'},
   {'persian-digits', '۲.۳.۱', 'Persian digits'},
   {'arabic-digits', '٢.٣.١', 'Arabic digits'}
 }) do
   assert(docref.reference('local', case[1], 'number') == case[2])
   assert(docref.reference('local', case[1], 'name') == case[3])
   assert(docref.reference('local', case[1], 'page') == '1')
 end
 assert(docref.reference('local', 'no-separator', 'name') == '۱۲۳abc')
 assert(not pcall(docref.reference, 'local', 'no-separator', 'number'))
 local ok, msg = pcall(docref.reference, 'local', 'dup-different', 'name')
 assert(not ok and msg:find('Ambiguous PDF bookmark', 1, true))
 ok, msg = pcall(docref.reference, 'local', 'dup-same', 'name')
 assert(not ok and msg:find('Ambiguous PDF bookmark', 1, true))
 assert(docref.link_target('local', 'direct') == nil)
 assert(docref.link_target('remote', 'direct') == nil)
}
\section{Reference \docref{local}{target}; \docnameref*{local}{preface}}
Local \docref{local}{target}; remote \docref{remote}{target};
legacy \docref{legacy}{sec:target}.
\docnameref{local}{preface}.
Unlinked: \docref{local}{direct}, \docnameref{local}{direct},
\docpageref{remote}{direct}, \docref*{remote}{target}.
\begin{itemize}
\item List reference: \docref*{local}{target}, \docnameref*{local}{target},
\docpageref*{local}{target}.
\item Linked reference: \docref{local}{target}.
\begin{enumerate}
\item Nested reference: \docref*{local}{opening}.
\end{enumerate}
\end{itemize}
\par\begingroup\fontspec{Amiri}
Latin: \docref*{local}{latin-digits} | \docnameref*{local}{latin-digits} | \docpageref*{local}{latin-digits}.\par
Persian: \docref*{local}{persian-digits} | \docnameref*{local}{persian-digits} | \docpageref*{local}{persian-digits}.\par
Arabic: \docref*{local}{arabic-digits} | \docnameref*{local}{arabic-digits} | \docpageref*{local}{arabic-digits}.\par
\endgroup
\end{document}
""")
    for name in ("manual", "manual"):
        result = subprocess.run(["lualatex", "-halt-on-error", "-interaction=nonstopmode", name + ".tex"],
                                cwd=work, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if result.returncode:
            raise RuntimeError(result.stdout)
    writer = PdfWriter(clone_from=work / "manual.pdf")
    writer.add_outline_item("3.2 Direct target", 0)
    writer.add_outline_item("عنوان فارسی", 1)
    writer.add_outline_item("1.2.3 Latin digits", 1)
    writer.add_outline_item("۲.۳.۱ Persian digits", 1)
    writer.add_outline_item("٢.٣.١ Arabic digits", 1)
    writer.add_outline_item("۱۲۳abc", 1)
    parent = writer.add_outline_item("Parent", 0)
    writer.add_outline_item("Nested heading", 1, parent=parent)
    for page in (0, 1):
        writer.add_outline_item("Duplicate different", page)
    for _ in range(2):
        writer.add_outline_item("Duplicate same", 0)
    writer.write(work / "augmented.pdf")
    (work / "augmented.pdf").replace(work / "manual.pdf")
    for order, prefix in (("before", r"\def\HyperFirst{1}"), ("after", ""),
                          ("numeric", r"\def\NumericReference{1}"),
                          ("nohyper", r"\def\NoHyper{1}")):
        for _ in range(2):
            result = subprocess.run(["lualatex", "-halt-on-error", "-interaction=nonstopmode",
                                     "-jobname=" + order, prefix + r"\input{case.tex}"],
                                    cwd=work, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True)
            if result.returncode:
                raise RuntimeError(result.stdout)
        reader = PdfReader(work / (order + ".pdf"))
        text = subprocess.run(["pdftotext", "-layout", str(work / (order + ".pdf")), "-"],
                              check=True, capture_output=True, text=True).stdout
        assert "List reference: 2, Useful heading, 1." in text, (order, text)
        assert "Linked reference: 2." in text, (order, text)
        assert "Nested reference: 1." in text, (order, text)
        for expected in ("1.2.3 | Latin digits | 1", "۲.۳.۱ | Persian digits | 1",
                         "٢.٣.١ | Arabic digits | 1"):
            assert expected in text, (order, expected, text)
        actions = [ref.get_object()["/A"] for page in reader.pages
                   for ref in (page["/Annots"].get_object() if page.get("/Annots") else [])
                   if "/A" in ref.get_object()]
        if order == "nohyper":
            assert not actions, actions
            print(order, "bookmark values without hyperref verified")
            continue
        assert actions[0]["/S"] == "/GoToR" and actions[0]["/D"] == "section.2", actions
        assert actions[1]["/S"] == "/GoToR" and actions[1]["/D"] == "section.2", actions
        assert actions[2]["/URI"] == "https://example.invalid/manual.pdf?lang=en&v=1#nameddest=section.2", actions
        assert actions[3]["/URI"] == "https://example.invalid/manual.pdf#section.2", actions
        assert actions[4]["/S"] == "/GoToR" and actions[4]["/D"] == "section*.1", actions
        assert len(actions) == 6, actions
        assert actions[5]["/S"] == "/GoToR" and actions[5]["/D"] == "section.2", actions
        assert any("Reference 2; Preface" in item.title for item in reader.outline), reader.outline
        assert "Token not allowed in a PDF string" not in (work / (order + ".log")).read_text()
        print(order, "named/direct destinations, duplicates, Unicode, nesting, page labels and links verified")
