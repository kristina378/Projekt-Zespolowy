import time

import ollama

# Nazwa musi być dokładnie taka sama jak przy pobieraniu modelu
MODEL = "SpeakLeash/bielik-minitron-7B-v3.0-instruct:Q4_K_M"


def ask(question):
    # Ollama musi działać w tle (ikona w zasobniku),
    # inaczej dostaniemy błąd połączenia
    response = ollama.chat(
        model=MODEL,
        messages=[{"role": "user", "content": question}],
    )
    return response["message"]["content"]


if __name__ == "__main__":
    print("Zadaj pytanie modelowi (pusta linia kończy program)")

    while True:
        question = input("> ")
        if not question:
            break

        # Mierzymy czas, bo przy wyborze modelu liczy się też szybkość
        start = time.perf_counter()
        answer = ask(question)
        elapsed = time.perf_counter() - start

        print(answer)
        print(f"(czas odpowiedzi: {elapsed:.1f} s)\n")