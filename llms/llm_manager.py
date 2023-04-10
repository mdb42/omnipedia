
class LLMManager:
    def __init__(self):
        print("Initializing LLMManager...")
        self.current_input = ""
        self.current_output = ""
    
    def generate_llm_response(self, input_text: str):
        print("Generating LLM response...")
        self.current_input = input_text
        self.current_output = "This is a test response."
    
    def get_current_output(self):
        print("Getting current output...")
        return self.current_output



