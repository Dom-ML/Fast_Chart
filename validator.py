import re
from typing import List, Tuple


class MermaidValidator:
    """A comprehensive Mermaid chart validator following official syntax guidelines."""
    
    def __init__(self):
        # Updated diagram types (including newer ones and common variations)
        self.valid_diagrams = [
            'flowchart', 'graph', 'sequenceDiagram', 'classDiagram', 
            'stateDiagram', 'stateDiagram-v2', 'erDiagram', 'journey', 
            'gantt', 'pie', 'quadrantChart', 'requirement', 'gitgraph', 
            'mindmap', 'timeline', 'zenuml', 'sankey', 'block-beta', 
            'architecture-beta', 'packet-beta'
        ]
    
    def validate_mermaid_chart(self, chart_code: str) -> str:
        """
        Validates a Mermaid chart against official syntax guidelines.
        
        Args:
            chart_code: The Mermaid chart code as a string.
            
        Returns:
            A message indicating whether the chart is valid or detailing syntax errors.
        """
        if not chart_code or not chart_code.strip():
            return "Error: Empty or invalid chart code provided."
        
        chart_code = chart_code.strip()
        lines = chart_code.split('\n')
        
        # Get diagram type from first non-empty line
        first_line = next((line.strip() for line in lines if line.strip()), "")
        
        # Check if it starts with valid Mermaid directive
        diagram_match = re.match(r'^(' + '|'.join(self.valid_diagrams) + r')(\s|$)', first_line, re.IGNORECASE)
        if not diagram_match:
            return f"Error: Chart must start with a valid Mermaid diagram type. Found: '{first_line}'"
        
        diagram_type = diagram_match.group(1).lower()
        errors = []
        warnings = []
        
        # Validate based on diagram type
        if diagram_type in ['flowchart', 'graph']:
            errors.extend(self._validate_flowchart(chart_code, lines))
        elif diagram_type == 'sequencediagram':
            errors.extend(self._validate_sequence_diagram(chart_code, lines))
        elif diagram_type in ['classdiagram', 'classDiagram']:
            errors.extend(self._validate_class_diagram(chart_code, lines))
        
        # General validations
        errors.extend(self._validate_general_syntax(chart_code, lines))
        
        # Compile results
        if errors:
            error_msg = "Mermaid chart contains syntax errors:\n" + "\n".join(f"- {error}" for error in errors)
            if warnings:
                error_msg += "\n\nWarnings:\n" + "\n".join(f"- {warning}" for warning in warnings)
            return error_msg
        elif warnings:
            return "The Mermaid chart syntax is valid but has warnings:\n" + "\n".join(f"- {warning}" for warning in warnings)
        else:
            return "The Mermaid chart syntax is valid and follows official guidelines."
    
    def _validate_flowchart(self, chart_code: str, lines: List[str]) -> List[str]:
        """Validate flowchart-specific syntax."""
        errors = []
        
        # Check for proper arrow syntax in flowcharts
        invalid_arrows = re.findall(r'(?<!\-)\->(?!\-)', chart_code)  # Find -> not part of -->
        if invalid_arrows:
            errors.append("Invalid arrow syntax: use '-->' instead of '->' for flowcharts")
        
        # Check for valid node shapes - be more permissive
        node_pattern = r'[A-Za-z0-9_-]+(?:\[[^\]]*\]|\([^)]*\)|\{[^}]*\}|>\s*[^<]*\]|\[\([^)]*\)\])'
        
        # Look for node definitions in connections
        connections = re.findall(r'([A-Za-z0-9_-]+)\s*(?:-->|---|\-\.\->|\-\-\-\>)\s*([A-Za-z0-9_-]+)', chart_code)
        if not connections:
            # Check for standalone node definitions
            if not re.search(node_pattern, chart_code):
                errors.append("Flowchart should contain node definitions or connections")
        
        return errors
    
    def _validate_sequence_diagram(self, chart_code: str, lines: List[str]) -> List[str]:
        """Validate sequence diagram specific syntax."""
        errors = []
        
        # Check for participant definitions or usage
        has_participants = bool(re.search(r'participant\s+\w+', chart_code, re.IGNORECASE))
        has_messages = bool(re.search(r'\w+\s*-[->]+\s*\w+\s*:', chart_code))
        
        if not (has_participants or has_messages):
            errors.append("Sequence diagram should contain participant definitions or message flows")
        
        return errors
    
    def _validate_class_diagram(self, chart_code: str, lines: List[str]) -> List[str]:
        """Validate class diagram specific syntax."""
        errors = []
        
        # Check for class definitions
        has_classes = bool(re.search(r'class\s+\w+', chart_code, re.IGNORECASE))
        has_relationships = bool(re.search(r'\w+\s*[<>|*o-]+\s*\w+', chart_code))
        
        if not (has_classes or has_relationships):
            errors.append("Class diagram should contain class definitions or relationships")
        
        return errors
    
    def _validate_general_syntax(self, chart_code: str, lines: List[str]) -> List[str]:
        """Validate general syntax rules."""
        errors = []
        
        # Check for unmatched brackets/braces
        brackets = {'[': ']', '{': '}', '(': ')'}
        for open_br, close_br in brackets.items():
            open_count = chart_code.count(open_br)
            close_count = chart_code.count(close_br)
            if open_count != close_count:
                errors.append(f"Unmatched {open_br}{close_br} brackets detected")
        
        # Check for proper line endings and structure
        for i, line in enumerate(lines, 1):
            stripped_line = line.strip()
            if not stripped_line:
                continue
            
            # Check for common typos in keywords
            if re.match(r'flowchar[^t]|grap[^h]|sequenceDiagra[^m]', stripped_line, re.IGNORECASE):
                errors.append(f"Line {i}: Possible typo in diagram type keyword")
        
        return errors