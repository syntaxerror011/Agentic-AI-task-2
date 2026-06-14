from textual.app import App
from textual.widgets import Header, Footer, Input, RichLog
from textual import work
from agent import run_agent


class ResearchBotUI(App):

    BINDINGS = [
        ("ctrl+l", "clear_chat", "Clear"),
        ("ctrl+c", "quit", "Quit"),
    ]

    def compose(self):

        yield Header()

        yield RichLog(
            id="chat"
        )

        yield Input(
            placeholder="Ask a question..."
        )

        yield Footer()

    from agent import run_agent


    def on_input_submitted(self, event):

        chat = self.query_one("#chat")

        user_message = event.value

        event.input.value = ""

        chat.write(
            f"[USER] {user_message}"
        )

        chat.write(
            "[BOT] Thinking..."
        )

        self.ask_agent(
            user_message
        )

        try:

            answer = run_agent(
                user_message
            )

            chat.write(
                f"[BOT] {answer}"
            )

        except Exception as e:

            chat.write(
                f"[ERROR] {str(e)}"
            )    

    @work(thread=True)
    def ask_agent(
        self,
        question
    ):

        answer = run_agent(question)

        chat = self.query_one("#chat")

        self.call_from_thread(
            chat.write,
            f"[BOT] {answer}"
        )        

    

    def action_clear_chat(self):

        chat = self.query_one("#chat")

        chat.clear()


if __name__ == "__main__":

    ResearchBotUI().run()