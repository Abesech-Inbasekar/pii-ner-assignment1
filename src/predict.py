import json
import argparse
import torch
import re
from transformers import AutoTokenizer, AutoModelForTokenClassification
from labels import ID2LABEL, label_is_pii
import os


def bio_to_spans(text, offsets, label_ids, logits=None, confidence_threshold=0.5):
    """
    Convert BIO tags to entity spans with improved robustness.
    
    Args:
        text: Original text
        offsets: Token offsets (start, end) for each token
        label_ids: Predicted label IDs for each token
        logits: Optional logits for confidence filtering (shape: [seq_len, num_labels])
        confidence_threshold: Minimum confidence score (0-1) for entity acceptance
    
    Returns:
        List of tuples (start, end, label, confidence)
    """
    spans = []
    current_label = None
    current_start = None
    current_end = None
    current_confidences = []

    for i, ((start, end), lid) in enumerate(zip(offsets, label_ids)):
        # Skip special tokens (CLS, SEP, PAD)
        if start == 0 and end == 0:
            continue
        
        label = ID2LABEL.get(int(lid), "O")
        
        # Calculate confidence if logits provided
        confidence = 1.0
        if logits is not None and i < len(logits):
            probs = torch.softmax(logits[i], dim=-1)
            confidence = float(probs[int(lid)])
        
        if label == "O":
            # End current span if exists
            if current_label is not None:
                avg_conf = sum(current_confidences) / len(current_confidences) if current_confidences else 0.0
                if avg_conf >= confidence_threshold:
                    spans.append((current_start, current_end, current_label, avg_conf))
                current_label = None
                current_confidences = []
            continue

        # Parse BIO tag
        if "-" not in label:
            # Malformed label, treat as O
            if current_label is not None:
                avg_conf = sum(current_confidences) / len(current_confidences) if current_confidences else 0.0
                if avg_conf >= confidence_threshold:
                    spans.append((current_start, current_end, current_label, avg_conf))
                current_label = None
                current_confidences = []
            continue
            
        prefix, ent_type = label.split("-", 1)
        
        if prefix == "B":
            # Save previous span if exists
            if current_label is not None:
                avg_conf = sum(current_confidences) / len(current_confidences) if current_confidences else 0.0
                if avg_conf >= confidence_threshold:
                    spans.append((current_start, current_end, current_label, avg_conf))
            # Start new span
            current_label = ent_type
            current_start = start
            current_end = end
            current_confidences = [confidence]
            
        elif prefix == "I":
            if current_label == ent_type:
                # Continue current span
                current_end = end
                current_confidences.append(confidence)
            else:
                # I- tag without matching B- tag or type mismatch
                # Save previous span if exists
                if current_label is not None:
                    avg_conf = sum(current_confidences) / len(current_confidences) if current_confidences else 0.0
                    if avg_conf >= confidence_threshold:
                        spans.append((current_start, current_end, current_label, avg_conf))
                # Start new span (treat orphan I- as B-)
                current_label = ent_type
                current_start = start
                current_end = end
                current_confidences = [confidence]

    # Don't forget the last span
    if current_label is not None:
        avg_conf = sum(current_confidences) / len(current_confidences) if current_confidences else 0.0
        if avg_conf >= confidence_threshold:
            spans.append((current_start, current_end, current_label, avg_conf))

    return spans


def validate_entity(text, start, end, label):
    """
    Validate entity against format rules to reduce false positives.
    
    Returns: (is_valid, confidence_boost)
    """
    entity_text = text[start:end].strip()
    
    if label == "PHONE":
        # Phone should have digits
        digits = re.sub(r'\D', '', entity_text)
        if len(digits) < 7:  # Too short for phone
            return False, 0.0
        if len(digits) == 10:  # Perfect US phone
            return True, 0.1
        if len(digits) >= 7:  # Partial or international
            return True, 0.0
        return False, 0.0
    
    elif label == "EMAIL":
        # Email should have @ and domain
        if '@' not in entity_text:
            return False, 0.0
        parts = entity_text.split('@')
        if len(parts) != 2:
            return False, 0.0
        username, domain = parts
        if not username or not domain:
            return False, 0.0
        # Check for domain with dot
        if '.' in domain or ' dot ' in domain.lower():
            return True, 0.1
        return True, 0.0
    
    elif label == "CREDIT_CARD":
        # Credit card should have enough digits
        digits = re.sub(r'\D', '', entity_text)
        if len(digits) < 13:  # Too short
            return False, 0.0
        if len(digits) in [13, 14, 15, 16]:  # Valid card lengths
            return True, 0.1
        if len(digits) > 16:  # Too long
            return False, 0.0
        return True, 0.0
    
    elif label == "PERSON_NAME":
        # Name should have at least one letter
        if not re.search(r'[a-zA-Z]', entity_text):
            return False, 0.0
        # Reject very short names unless capitalized
        if len(entity_text) < 2:
            return False, 0.0
        return True, 0.0
    
    elif label == "DATE":
        # Date should have numbers or month names
        has_number = re.search(r'\d', entity_text)
        has_month = re.search(r'\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|january|february|march|april|may|june|july|august|september|october|november|december)\b', entity_text.lower())
        if has_number or has_month:
            return True, 0.0
        return False, 0.0
    
    elif label in ["CITY", "LOCATION"]:
        # Location should have at least one letter
        if not re.search(r'[a-zA-Z]', entity_text):
            return False, 0.0
        # Reject very short locations
        if len(entity_text) < 2:
            return False, 0.0
        return True, 0.0
    
    return True, 0.0  # Default: accept


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model_dir", default="out")
    ap.add_argument("--model_name", default=None)
    ap.add_argument("--input", default="data/dev.jsonl")
    ap.add_argument("--output", default="out/dev_pred.json")
    ap.add_argument("--max_length", type=int, default=256)
    ap.add_argument("--confidence_threshold", type=float, default=0.5, 
                    help="Minimum confidence for entity predictions")
    ap.add_argument("--use_validation", action="store_true", 
                    help="Enable entity format validation")
    ap.add_argument(
        "--device", default="cuda" if torch.cuda.is_available() else "cpu")
    args = ap.parse_args()

    tokenizer = AutoTokenizer.from_pretrained(
        args.model_dir if args.model_name is None else args.model_name)
    model = AutoModelForTokenClassification.from_pretrained(args.model_dir)
    model.to(args.device)
    model.eval()

    results = {}

    with open(args.input, "r", encoding="utf-8") as f:
        for line in f:
            obj = json.loads(line)
            text = obj["text"]
            uid = obj["id"]

            enc = tokenizer(
                text,
                return_offsets_mapping=True,
                truncation=True,
                max_length=args.max_length,
                return_tensors="pt",
            )
            offsets = enc["offset_mapping"][0].tolist()
            input_ids = enc["input_ids"].to(args.device)
            attention_mask = enc["attention_mask"].to(args.device)

            with torch.no_grad():
                out = model(input_ids=input_ids, attention_mask=attention_mask)
                logits = out.logits[0]
                pred_ids = logits.argmax(dim=-1).cpu().tolist()

            # Use enhanced BIO decoding with confidence
            spans = bio_to_spans(text, offsets, pred_ids, logits=logits.cpu(), 
                               confidence_threshold=args.confidence_threshold)
            
            ents = []
            for s, e, lab, conf in spans:
                # Apply validation if enabled
                is_valid = True
                confidence_boost = 0.0
                
                if args.use_validation:
                    is_valid, confidence_boost = validate_entity(text, s, e, lab)
                    if not is_valid:
                        continue  # Skip invalid entities
                
                final_confidence = min(1.0, conf + confidence_boost)
                
                ents.append(
                    {
                        "start": int(s),
                        "end": int(e),
                        "label": lab,
                        "pii": bool(label_is_pii(lab)),
                    }
                )
            results[uid] = ents

    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"Wrote predictions for {len(results)} utterances to {args.output}")


if __name__ == "__main__":
    main()
