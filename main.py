from config.settings import DATA_DIR, DATABASE_PATH, LOG_DIR
from app.agent import SeedAgent
from app.memory import Memory


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    agent = SeedAgent(Memory(DATABASE_PATH))

    print("\nSL Sinhala AI — Seed v0.1")
    print("පිටවීමට exit ලියන්න. මෙය දැනට සැලසුම් සහ මතකය පමණක් භාවිත කරයි.")

    while True:
        user_text = input("\nඔබ: ").strip()
        if user_text.lower() == "exit":
            print("SL Sinhala AI: නැවත හමුවෙමු.")
            break
        print("\nSL Sinhala AI:", agent.handle(user_text))


if __name__ == "__main__":
    main()
