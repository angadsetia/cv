"""
llm/model_loader.py

Loads the LLM once at startup and exposes a run_inference() function.
Supports two backends:
  - HuggingFace Transformers (default, GPU recommended)
  - llama.cpp via llama-cpp-python (CPU-friendly GGUF models)
"""

import config
from utils.logger import get_logger

logger = get_logger(__name__)

_model = None
_tokenizer = None
_llama_cpp_model = None


def load_model():
    """
    Loads the model into memory and returns a model handle.
    Call this once at startup; pass the handle to run_inference().
    """
    global _model, _tokenizer, _llama_cpp_model

    if config.USE_LLAMACPP:
        return _load_llamacpp()
    else:
        return _load_transformers()


def _load_transformers():
    global _model, _tokenizer

    if _model is not None:
        logger.info("LLM already loaded — reusing cached model")
        return {"type": "transformers", "model": _model, "tokenizer": _tokenizer}

    logger.info(f"Loading HuggingFace model: {config.LLM_MODEL_ID}")
    logger.info(f"  4-bit quantization: {config.LLM_USE_4BIT}")
    logger.info(f"  Device: {config.LLM_DEVICE}")

    try:
        from transformers import AutoTokenizer, AutoModelForCausalLM, BitsAndBytesConfig
        import torch

        _tokenizer = AutoTokenizer.from_pretrained(
            config.LLM_MODEL_ID,
            trust_remote_code=True,
        )

        load_kwargs = {
            "trust_remote_code": True,
            "device_map": config.LLM_DEVICE,
        }

        if config.LLM_USE_4BIT:
            bnb_config = BitsAndBytesConfig(
                load_in_4bit=True,
                bnb_4bit_use_double_quant=True,
                bnb_4bit_quant_type="nf4",
                bnb_4bit_compute_dtype=torch.float16,
            )
            load_kwargs["quantization_config"] = bnb_config
        else:
            load_kwargs["torch_dtype"] = torch.float16

        _model = AutoModelForCausalLM.from_pretrained(
            config.LLM_MODEL_ID,
            **load_kwargs,
        )
        _model.eval()

        logger.info("HuggingFace model loaded successfully")
        return {"type": "transformers", "model": _model, "tokenizer": _tokenizer}

    except ImportError as e:
        logger.error(f"Missing dependency: {e}. Run: pip install transformers bitsandbytes accelerate")
        raise
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        raise


def _load_llamacpp():
    global _llama_cpp_model

    if _llama_cpp_model is not None:
        logger.info("llama.cpp model already loaded — reusing")
        return {"type": "llamacpp", "model": _llama_cpp_model}

    logger.info(f"Loading llama.cpp GGUF model: {config.LLAMACPP_MODEL_PATH}")

    try:
        from llama_cpp import Llama

        _llama_cpp_model = Llama(
            model_path=config.LLAMACPP_MODEL_PATH,
            n_ctx=4096,
            n_threads=8,    # adjust to your CPU core count
            verbose=False,
        )
        logger.info("llama.cpp model loaded successfully")
        return {"type": "llamacpp", "model": _llama_cpp_model}

    except ImportError:
        logger.error("llama-cpp-python not installed. Run: pip install llama-cpp-python")
        raise


def run_inference(llm_handle: dict, prompt: str) -> str:
    """
    Runs inference with the loaded model.
    Accepts either a transformers or llama.cpp handle.
    Returns the generated text string.
    """
    if llm_handle["type"] == "transformers":
        return _infer_transformers(llm_handle, prompt)
    elif llm_handle["type"] == "llamacpp":
        return _infer_llamacpp(llm_handle, prompt)
    else:
        raise ValueError(f"Unknown LLM handle type: {llm_handle['type']}")


def _infer_transformers(handle: dict, prompt: str) -> str:
    import torch

    model     = handle["model"]
    tokenizer = handle["tokenizer"]

    # Format as chat message if the model supports it
    messages = [{"role": "user", "content": prompt}]
    try:
        formatted = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
    except Exception:
        formatted = prompt  # fallback for models without chat template

    inputs = tokenizer(formatted, return_tensors="pt").to(model.device)

    with torch.no_grad():
        outputs = model.generate(
            **inputs,
            max_new_tokens=config.LLM_MAX_NEW_TOKENS,
            temperature=config.LLM_TEMPERATURE,
            do_sample=config.LLM_TEMPERATURE > 0,
            pad_token_id=tokenizer.eos_token_id,
        )

    # Decode only the newly generated tokens (not the prompt)
    new_tokens = outputs[0][inputs["input_ids"].shape[1]:]
    return tokenizer.decode(new_tokens, skip_special_tokens=True).strip()


def _infer_llamacpp(handle: dict, prompt: str) -> str:
    model = handle["model"]

    output = model(
        prompt,
        max_tokens=config.LLM_MAX_NEW_TOKENS,
        temperature=config.LLM_TEMPERATURE,
        echo=False,
    )
    return output["choices"][0]["text"].strip()
