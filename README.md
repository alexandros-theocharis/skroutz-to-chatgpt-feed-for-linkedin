# ChatGPT Business Hub feed από Skroutz XML — δωρεάν, αυτόματα, χωρίς server

Αυτό το πακέτο μετατρέπει το Skroutz XML του e-shop σου σε feed για το
ChatGPT Business Hub και το ανανεώνει μόνο του κάθε μέρα, δωρεάν, μέσω
GitHub Actions + GitHub Pages.

## Αρχεία
- `skroutz_to_chatgpt_feed.py` — η μετατροπή XML → JSONL.gz. Άλλαξε μόνο τις
  πρώτες γραμμές (XML_URL, SELLER_NAME).
- `.github/workflows/daily-feed.yml` — ο καθημερινός αυτοματισμός.

## Πώς δουλεύει
1. Κάθε μέρα 04:00 UTC το GitHub κατεβάζει το Skroutz XML σου.
2. Το script φτιάχνει το `chatgpt-products.jsonl.gz` με έλεγχο ασφαλείας
   (αν οι γραμμές πέσουν >20%, κρατάει το προηγούμενο αρχείο).
3. Το αρχείο δημοσιεύεται στο GitHub Pages:
   `https://<username>.github.io/<repo>/chatgpt-products.jsonl.gz`
4. Το ChatGPT Business Hub το τραβάει καθημερινά από αυτό το URL.

## Σημειώσεις
- Το repo πρέπει να είναι **Public** (τα δεδομένα καταλόγου είναι ούτως ή άλλως δημόσια).
- Σε public repo, τα GitHub Actions και το GitHub Pages είναι **δωρεάν**.
- Το workflow κάνει κάθε μέρα ένα μικρό commit (`.github/last-run.txt`) ώστε
  το GitHub να μην απενεργοποιήσει τον προγραμματισμό μετά από 60 ημέρες αδράνειας.
- Το `report.json` ανεβαίνει ως artifact σε κάθε run: δείχνει πόσα προϊόντα
  πέρασαν και πόσα απορρίφθηκαν (π.χ. χωρίς brand ή εικόνα).
