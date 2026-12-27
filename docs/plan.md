# Six Theosophic Points

The base is Jacob Böhme (Boehme), *Six Theosophic Points and Other Writings*, newly translated into English by John Rolleston Earle, M.A. (London: Constable and Company Ltd, 1919; printed by T. and A. Constable, Edinburgh). It holds four works, each with its own divisional title: *Six Theosophic Points* (pp. 1–112), *Six Mystical Points* (pp. 113–137), *On the Earthly and Heavenly Mystery* (pp. 139–162) and *On the Divine Intuition* (pp. 163–208). There is no index, translator's preface or illustration.

## Why this edition

This is the first edition of Earle's translation. Knopf's New York edition of 1920 has the same text in another setting (its lines and pages break elsewhere). The 1958 Ann Arbor reprint adds an essay by Berdyaev that may be in copyright, so it is not used.

## Rights

- United States: published 1919, public domain.
- Life + 70: Böhme died in 1624. The Internet Archive's library record and VIAF give the translator as Earle, John Rolleston, 1864–1933, so his copyright ended with 2003. The death year rests on library authority records; no obituary was found.

## Why do it: the existing editions

Searched on 2026-12-27. Project Gutenberg has Böhme's *Dialogues on the Supersensual Life* and no edition of this book. Standard Ebooks has no Böhme. Wikisource has only a publisher's notice of the book (*The Borzoi 1920*). A Faded Page author search showed no edition. The Internet Archive has scans with uncorrected OCR.

## Scans and vote

- Base: https://archive.org/details/sixtheosophicpoi00bhme_0, 500 ppi, University of North Carolina at Chapel Hill copy (Constable, 1919). Edge check: 0 of 376 page sides flagged, and full left and right pages were looked at.
- Witness: https://archive.org/details/sixtheosophicpoi0000jaco_d6u3, 360 ppi (Constable, 1919). Edge check: 0 of 376.
- Witness: https://archive.org/details/in.ernet.dli.2015.154487, 600 ppi black and white (Constable, 1919; Digital Library of India). Edge check: 1 of 382. It has no hOCR: scripts/djvu_to_hocr.py makes one from its DjVu XML. It leaves out the blank pages, so its leaves slip against the printed pages; reconcile.py finds each page by its words.

The Archive's OCR of the base and the first witness is Tesseract's, so local Tesseract reads only the second. With Apple Vision's reading of all three there are seven readings.

Two copies of the New York edition (Knopf, 1920) were tried first as witnesses: https://archive.org/details/sixtheosophicpoi00bhme and https://archive.org/details/sixtheosophicpoi00bh. They are another setting and cannot vote line by line. Their six readings are used instead as an independent check of the finished text (scripts/compare_new_york.py, proofreading/new-york.md).

Pages are named by scan leaf. Leaf = printed page + 12 throughout (p. 1 = leaf 13, p. 208 = leaf 220); leaf = roman page + 4 in the front matter (title page iii = leaf 7, Contents v–vii = leaves 9–11).
