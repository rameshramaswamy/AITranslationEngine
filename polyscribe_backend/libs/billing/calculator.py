import math

class CostCalculator:
    # Prices per 1k tokens (Approximate Enterprise Rates)
    # Input / Output
    RATES = {
        "gpt-4o": (0.005, 0.015),
        "claude-3-5-sonnet": (0.003, 0.015),
        "gpt-3.5-turbo": (0.0005, 0.0015)
    }
    
    # Average tokens per word (English to Romance langs)
    TOKENS_PER_WORD = 1.3

    @staticmethod
    def estimate_job_cost(word_count: int, model: str = "gpt-4o") -> float:
        """
        Returns estimated cost in USD.
        Translation involves:
        1. Input (Source)
        2. Output (Target ~1.1x length)
        3. Editor Pass (Input Target + Source, Output Target)
        4. Evaluator Pass (Input Target + Source, Output JSON)
        
        Rough heuristic: 1 word ~ 4 processing passes.
        """
        total_tokens = word_count * CostCalculator.TOKENS_PER_WORD * 4
        
        # Blended rate (Input/Output average)
        input_rate, output_rate = CostCalculator.RATES.get(model, (0.01, 0.03))
        avg_rate = (input_rate + output_rate) / 2
        
        cost_usd = (total_tokens / 1000) * avg_rate
        return round(cost_usd, 4)

    @staticmethod
    def calculate_actual_cost(usage_log: dict) -> float:
        """
        Calculates exact cost from LLM usage metadata.
        usage_log = {"input_tokens": 500, "output_tokens": 200, "model": "gpt-4o"}
        """
        model = usage_log.get("model", "gpt-4o")
        i_tokens = usage_log.get("input_tokens", 0)
        o_tokens = usage_log.get("output_tokens", 0)
        
        i_rate, o_rate = CostCalculator.RATES.get(model, (0.01, 0.03))
        
        cost = (i_tokens / 1000 * i_rate) + (o_tokens / 1000 * o_rate)
        return round(cost, 4)