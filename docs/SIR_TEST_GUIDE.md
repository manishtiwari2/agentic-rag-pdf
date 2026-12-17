# Test guide: Agentic PDF RAG

Thank you for testing. The app answers questions about your English PDFs, and every answer cites its page. Everything runs on my laptop. No cloud AI is used.

## Open it
1. Open the link I sent (it starts with `https://`). It works only while my laptop is on.
2. Click **Register**, make an account with any email and a password of at least 12 characters, then log in.

## Try these (about 20 minutes)
1. Upload an English PDF (a report or a paper with tables works best). Wait until it shows **Ready**. Long PDFs take a few minutes.
2. Ask a question whose answer is in the text.
3. Ask a question whose answer is in a table.
4. Ask a question the PDF cannot answer. It should refuse, not guess.
5. Click a citation. The PDF should open on the cited page. Check that the answer is really there.
6. Click **Helpful** or **Not helpful** under an answer.
7. Upload a scanned PDF (a photo of pages). It should be refused.
8. Upload a PDF that is not in English. It should be refused.

## What to send back
For any answer that looks wrong, send:
- the PDF name and your question
- the answer you got, and the answer you expected
- the page where the right answer is
- how long the answer took

Anything else is welcome too: things that are confusing, slow or broken.

## Known limits
- It runs on a laptop CPU, so an answer can take a while.
- Questions about charts and pictures are weak on this laptop setup. Figure reading needs a GPU.
- Only English PDFs with a text layer are supported.
