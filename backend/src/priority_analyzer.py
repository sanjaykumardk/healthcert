# backend/src/priority_analyzer.py

def analyze_priority(symptoms):
    """
    Analyzes patient symptoms to determine a priority level.

    Args:
        symptoms (list): A list of symptoms reported by the patient.

    Returns:
        tuple: A tuple containing the priority level (str) and a rationale (str).
    """
    # Define high-priority symptoms. Case-insensitive matching.
    high_priority_symptoms = ["breathing-difficulty"]

    # Define medium-priority symptoms.
    medium_priority_symptoms = ["fever", "cough"]

    # Convert all submitted symptoms to lowercase for reliable matching
    symptoms_lower = [s.lower() for s in symptoms]

    # Check for high priority
    if any(symptom in symptoms_lower for symptom in high_priority_symptoms):
        return ("High", "Patient reports difficulty in breathing.")

    # Check for medium priority
    if any(symptom in symptoms_lower for symptom in medium_priority_symptoms):
        return ("Medium", "Patient reports common moderate symptoms like fever or cough.")

    # Default to low priority
    return ("Low", "Patient reports mild symptoms.")
