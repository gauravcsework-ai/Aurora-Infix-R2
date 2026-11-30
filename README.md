# Aurora Infix

**Voice-first inventory and *khata* (credit ledger) assistant for *kirana* stores**, built for the **Scaler × Wispr Flow ("India Runs on Voice")** hackathon.

## Why Voice-First for Kirana Stores?

**Aurora Infix** is a voice-first inventory and *khata* (credit ledger) assistant designed for neighborhood *kirana* store owners across India. Across cities, towns, and semi-urban hubs, millions of independent *kirana* shops form the backbone of daily household essentials. Yet running one is a high-speed balancing act: during peak morning and evening rush hours, a single shopkeeper or family team weighs loose grains and sugar, reaches for pouches and biscuits, hands over change, answers questions, and manages lines of waiting customers. In that environment, stopping to tap entries into a mobile app, hunt through menus, or type on a point-of-sale screen breaks the rhythm of the counter. As a result, inventory updates and *udhaar* (customer credit) entries often get postponed until the end of the day - or skipped altogether - leading to forgotten credit balances, sudden stockouts on fast-moving staples, and unclear margins.

Speaking is the most natural way to operate a *kirana* counter because the shopkeeper’s hands and eyes are already busy with physical goods and people. A store owner does not think in rigid database fields or English menu labels; they think and speak in fluid, everyday language - switching effortlessly between Hindi, Hinglish, Odia, or other regional languages, and using colloquial pack and measurement terms like *peti*, *bora*, *pouch*, *aadha kilo*, or price-based references like *"50 waale chips."* When a delivery arrives or a regular customer asks to put items on *khata*, speaking allows the owner to record the change in the exact moment it happens without putting down a scoop, packet, or weighing scale.

With **Aurora Infix**, voice becomes both input and feedback. By capturing natural speech through Wispr Flow - where local SKU names, brand variants, and customer names help disambiguate fast, accented, or code-switched phrases - the system understands each transaction and turns spoken sentences into structured actions: creating sales and purchase records, updating live inventory, calculating profit and expenses, updating customer credit (*khata*), checking whether stock needs replenishment, predicting potential shortages from sales pace, and generating practical recommendations for tomorrow. Concise spoken confirmation readbacks let the shopkeeper verify entries by ear, while an optional glanceable counter monitor displays live transcripts, stock deltas, low-stock alerts, profit/expense summaries, and *khata* updates without ever demanding typing.

For *kirana* owners who are more comfortable talking than typing, or who simply cannot afford to slow down at the counter, a voice-first workflow lowers friction from a chore to a habit. Instead of choosing between serving customers quickly and keeping accurate books, the shopkeeper can do both at once - building a clearer picture of daily movement, profit, customer credit, and tomorrow's replenishment needs through the simplest human interface of all: voice.

## Key Capabilities

- **Hands-Free Stock & Sale Updates:** Add incoming stock (`ADD_STOCK`) or deduct sold items (`RECORD_SALE`) using everyday Hinglish/regional phrasing and colloquial units (*peti*, *bora*, *pouch*, *aadha kilo*, *50 waale chips*).
- **Voice *Khata* (Udhaar) Tracking:** Log credit sales and repayments against customer names (`KHATA_CREDIT`, `KHATA_PAYMENT`) and ask for running balances by voice.
- **Low-Stock & Margin Queries:** Ask what is running low (`LOW_STOCK_QUERY`), check current stock (`CHECK_STOCK`), or undo a misheard entry (`UNDO_LAST`) by speaking naturally.
- **Domain-Biased Transcription:** Passes store SKU names, aliases, and regular customer names into Wispr Flow's `dictionary_context` so regional brand names and Hinglish terms are captured accurately.

## Example Voice Interactions

| Spoken Command | Interpreted Intent | Voice Readback |
| :--- | :--- | :--- |
| *"Aaj subah 20 packet Tata Salt aaya hai, cost 24 rupaye each"* | `ADD_STOCK` (`+20` Tata Salt @ `₹24`) | *"Added 20 packets of Tata Salt at ₹24 each. Current stock is 48."* |
| *"Ramesh bhaiya ko 2 kilo chawal aur 1 tel ka packet udhaar diya"* | `RECORD_SALE` + `KHATA_CREDIT` | *"Logged 2 kg rice and 1 oil packet on Ramesh's credit ledger."* |
| *"Kaunsa maal khatam hone wala hai?"* | `LOW_STOCK_QUERY` | *"Low stock: Sugar is down to 3 kg and Surf Excel to 4 pouches."* |
| *"Pichhla entry cancel karo"* | `UNDO_LAST` | *"Reverted the last transaction."* |

## Architecture Overview

```text
[Microphone / Audio Stream]
          │
          ▼
[Wispr Flow Voice Pipeline + dictionary_context]
          │
          ▼
[Intent & Entity Parser] ──► [Confirmation / Undo Guardrails]
          │
          ▼
[Inventory & Khata Store (SQLite / JSON)] ──► [TTS / Voice Readback]
```

## Project Structure

```text
aurora-infix/
├── README.md
├── data/
│   └── inventory.json        # Seed kirana SKUs, stock counts, reorder levels, and khata balances
├── backend/
│   ├── main.py               # Entry point: voice loop + API/state bridge for the frontend
│   ├── voice.py              # Wispr Flow audio/transcript handling + spoken readback
│   ├── parser.py             # Turns spoken text + quantities/units into actions
│   └── store.py              # Reads/writes inventory.json, low-stock checks, and undo
└── src/
    ├── index.html            # Counter monitor UI
    ├── style.css             # Styling for transcripts, deltas, low stock, and khata
    └── script.js             # Fetches/subscribes to backend state & renders UI
```


## Running Aurora with Docker

### Requirements
- Docker Desktop
- Docker Compose

### Start Aurora

Clone the repository:

```bash
git clone YOUR_PUBLIC_GITHUB_REPOSITORY_URL
cd YOUR_REPOSITORY_FOLDER
```

Build the application:

```bash
docker compose build
```

Start Aurora:

```bash
docker compose up
```

Open the application:

http://localhost:5000

### Stop Aurora

```bash
docker compose down
```

### View logs

```bash
docker compose logs -f aurora
```

### Technology Stack

- Python
- Flask
- PyTorch CPU
- Hugging Face Transformers
- Qwen3-0.6B
- HTML
- CSS
- JavaScript
- SQLite
- Docker
