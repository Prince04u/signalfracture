"""
SIGNALFRACTURE SFL Validator
Ultra-high complexity validator for Signal Fracture Language (SFL).
Performs comprehensive syntax and semantic validation with detailed error reporting.
"""

import asyncio
import logging
import re
from typing import Dict, List, Any, Optional, Union, Set, Tuple
from enum import Enum
from dataclasses import dataclass, field

from .sfl_parser import ASTNode, ASTNodeType, DeclarationNode
from .sfl_tokenizer import SFLToken, SFLTokenType

logger = logging.getLogger(__name__)

class ValidationSeverity(Enum):
    """Severity levels for validation issues."""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    SUGGESTION = "suggestion"

class ValidationCategory(Enum):
    """Categories of validation issues."""
    SYNTAX = "syntax"
    SEMANTICS = "semantics"
    TYPE_CHECKING = "type_checking"
    REFERENTIAL_INTEGRITY = "referential_integrity"
    PERFORMANCE = "performance"
    BEST_PRACTICES = "best_practices"
    SECURITY = "security"

@dataclass
class ValidationIssue:
    """Represents a validation issue."""
    severity: ValidationSeverity
    category: ValidationCategory
    message: str
    node: Optional[ASTNode] = None
    suggestion: Optional[str] = None
    rule_id: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            'severity': self.severity.value,
            'category': self.category.value,
            'message': self.message,
            'suggestion': self.suggestion,
            'rule_id': self.rule_id,
            'line': self.node.token.line if self.node and self.node.token else None,
            'column': self.node.token.column if self.node and self.node.token else None,
            'node_type': self.node.node_type.value if self.node else None,
            'context': self.context
        }

@dataclass
class ValidationResult:
    """Result of SFL validation."""
    is_valid: bool
    issues: List[ValidationIssue] = field(default_factory=list)
    summary: Dict[str, Any] = field(default_factory=dict)

    def add_issue(self, issue: ValidationIssue):
        """Add a validation issue."""
        self.issues.append(issue)

    def get_issues_by_severity(self, severity: ValidationSeverity) -> List[ValidationIssue]:
        """Get issues by severity level."""
        return [issue for issue in self.issues if issue.severity == severity]

    def get_issues_by_category(self, category: ValidationCategory) -> List[ValidationIssue]:
        """Get issues by category."""
        return [issue for issue in self.issues if issue.category == category]

    def has_errors(self) -> bool:
        """Check if there are any errors."""
        return any(issue.severity == ValidationSeverity.ERROR for issue in self.issues)

    def has_warnings(self) -> bool:
        """Check if there are any warnings."""
        return any(issue.severity == ValidationSeverity.WARNING for issue in self.issues)

class ValidationRule:
    """Base class for validation rules."""

    def __init__(self, rule_id: str, description: str):
        self.rule_id = rule_id
        self.description = description

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        """Validate a node and return issues."""
        raise NotImplementedError("Subclasses must implement validate method")

class SFLValidator:
    """Comprehensive validator for Signal Fracture Language (SFL)."""

    def __init__(self):
        self.validation_rules: List[ValidationRule] = []
        self.symbol_table: Dict[str, ASTNode] = {}
        self.type_table: Dict[str, str] = {}
        self.reference_table: Dict[str, Set[str]] = {}

        self._initialize_validation_rules()

        # Validation statistics
        self.stats = {
            'total_validations': 0,
            'rules_applied': 0,
            'issues_found': 0,
            'errors': 0,
            'warnings': 0,
            'suggestions': 0
        }

    def _initialize_validation_rules(self):
        """Initialize validation rules."""
        self.validation_rules = [
            # Syntax validation rules
            SyntaxStructureRule(),
            DeclarationCompletenessRule(),
            PropertyFormatRule(),

            # Semantic validation rules
            SymbolUniquenessRule(),
            TypeConsistencyRule(),
            ReferentialIntegrityRule(),

            # Type checking rules
            PropertyTypeRule(),
            ValueRangeRule(),

            # Performance rules
            ComplexityRule(),
            EntityCountRule(),

            # Best practices rules
            NamingConventionRule(),
            DocumentationRule(),
        ]

    async def validate_ast(self, ast: ASTNode) -> ValidationResult:
        """Validate SFL AST comprehensively."""
        self.stats['total_validations'] += 1

        result = ValidationResult(is_valid=True)

        # Phase 1: Symbol collection and basic structure validation
        await self._collect_symbols(ast, result)

        # Phase 2: Apply all validation rules
        await self._apply_validation_rules(ast, result)

        # Phase 3: Cross-reference validation
        await self._validate_cross_references(ast, result)

        # Phase 4: Semantic consistency validation
        await self._validate_semantic_consistency(ast, result)

        # Phase 5: Generate summary
        self._generate_validation_summary(result)

        # Update statistics
        self.stats['issues_found'] += len(result.issues)
        self.stats['errors'] += len(result.get_issues_by_severity(ValidationSeverity.ERROR))
        self.stats['warnings'] += len(result.get_issues_by_severity(ValidationSeverity.WARNING))
        self.stats['suggestions'] += len(result.get_issues_by_severity(ValidationSeverity.SUGGESTION))

        result.is_valid = not result.has_errors()

        return result

    async def _collect_symbols(self, ast: ASTNode, result: ValidationResult):
        """Collect symbols and perform basic structure validation."""
        def collect_from_node(node: ASTNode, path: str = ""):
            current_path = f"{path}/{node.node_type.value}" if path else node.node_type.value

            # Collect symbols for declarations
            if hasattr(node, 'alias') and node.alias:
                if node.alias in self.symbol_table:
                    result.add_issue(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        category=ValidationCategory.SEMANTICS,
                        message=f"Symbol '{node.alias}' already declared",
                        node=node,
                        rule_id="duplicate_symbol",
                        context={'existing_node': self.symbol_table[node.alias].node_type.value}
                    ))
                else:
                    self.symbol_table[node.alias] = node
                    self.type_table[node.alias] = node.node_type.value

            # Collect references
            if hasattr(node, 'properties'):
                for key, value in node.properties.items():
                    if isinstance(value, str) and value in self.symbol_table:
                        if value not in self.reference_table:
                            self.reference_table[value] = set()
                        self.reference_table[value].add(node.alias if hasattr(node, 'alias') else current_path)

            # Recursively collect from children
            for child in node.children:
                collect_from_node(child, current_path)

        collect_from_node(ast)

    async def _apply_validation_rules(self, ast: ASTNode, result: ValidationResult):
        """Apply all validation rules to the AST."""
        context = {
            'symbol_table': self.symbol_table,
            'type_table': self.type_table,
            'reference_table': self.reference_table,
            'validator': self
        }

        def apply_to_node(node: ASTNode):
            # Apply rules to current node
            for rule in self.validation_rules:
                try:
                    issues = await rule.validate(node, context)
                    for issue in issues:
                        result.add_issue(issue)
                    self.stats['rules_applied'] += 1
                except Exception as e:
                    logger.warning(f"Rule {rule.rule_id} failed on node {node.node_type.value}: {e}")

            # Apply to children
            for child in node.children:
                apply_to_node(child)

        apply_to_node(ast)

    async def _validate_cross_references(self, ast: ASTNode, result: ValidationResult):
        """Validate cross-references between entities."""
        # Check for dangling references
        for symbol, references in self.reference_table.items():
            if symbol not in self.symbol_table:
                for referrer in references:
                    referrer_node = self.symbol_table.get(referrer)
                    if referrer_node:
                        result.add_issue(ValidationIssue(
                            severity=ValidationSeverity.ERROR,
                            category=ValidationCategory.REFERENTIAL_INTEGRITY,
                            message=f"Reference to undefined symbol '{symbol}'",
                            node=referrer_node,
                            rule_id="dangling_reference",
                            context={'undefined_symbol': symbol}
                        ))

        # Check for circular dependencies
        await self._detect_circular_dependencies(ast, result)

        # Validate scenario entity relationships
        await self._validate_scenario_relationships(ast, result)

    async def _validate_semantic_consistency(self, ast: ASTNode, result: ValidationResult):
        """Validate semantic consistency across the entire AST."""
        # Check for logical inconsistencies
        emitters = [node for node in self.symbol_table.values() if node.node_type == ASTNodeType.EMITTER_DECLARATION]
        receivers = [node for node in self.symbol_table.values() if node.node_type == ASTNodeType.RECEIVER_DECLARATION]
        signals = [node for node in self.symbol_table.values() if node.node_type == ASTNodeType.SIGNAL_DECLARATION]
        scenarios = [node for node in self.symbol_table.values() if node.node_type == ASTNodeType.SCENARIO_DECLARATION]

        # Check minimum entity requirements
        if len(scenarios) > 0 and (len(emitters) == 0 or len(receivers) == 0):
            for scenario in scenarios:
                result.add_issue(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    category=ValidationCategory.SEMANTICS,
                    message="Scenario requires at least one emitter and one receiver",
                    node=scenario,
                    rule_id="scenario_entity_requirements"
                ))

        # Check signal-emitter relationships
        for signal in signals:
            if hasattr(signal, 'properties'):
                emitter_ref = signal.properties.get('EMITTER')
                if emitter_ref and emitter_ref not in [e.alias for e in emitters if hasattr(e, 'alias')]:
                    result.add_issue(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        category=ValidationCategory.REFERENTIAL_INTEGRITY,
                        message=f"Signal references unknown emitter '{emitter_ref}'",
                        node=signal,
                        rule_id="signal_emitter_reference"
                    ))

        # Validate property consistency
        await self._validate_property_consistency(ast, result)

    async def _detect_circular_dependencies(self, ast: ASTNode, result: ValidationResult):
        """Detect circular dependencies in the AST."""
        # Build dependency graph
        dependency_graph = {}

        def build_dependencies(node: ASTNode):
            if hasattr(node, 'alias') and node.alias:
                dependencies = set()

                # Find references in properties
                if hasattr(node, 'properties'):
                    for value in node.properties.values():
                        if isinstance(value, str) and value in self.symbol_table:
                            dependencies.add(value)
                        elif isinstance(value, list):
                            for item in value:
                                if isinstance(item, str) and item in self.symbol_table:
                                    dependencies.add(item)

                dependency_graph[node.alias] = dependencies

                # Process children
                for child in node.children:
                    build_dependencies(child)

        build_dependencies(ast)

        # Detect cycles using DFS
        visited = set()
        recursion_stack = set()

        def has_cycle(node: str) -> bool:
            visited.add(node)
            recursion_stack.add(node)

            for dependency in dependency_graph.get(node, set()):
                if dependency not in visited:
                    if has_cycle(dependency):
                        return True
                elif dependency in recursion_stack:
                    return True

            recursion_stack.remove(node)
            return False

        for node in dependency_graph:
            if node not in visited:
                if has_cycle(node):
                    # Find the scenario node for reporting
                    scenario_node = None
                    for n in self.symbol_table.values():
                        if hasattr(n, 'alias') and n.alias == node:
                            scenario_node = n
                            break

                    result.add_issue(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        category=ValidationCategory.SEMANTICS,
                        message=f"Circular dependency detected involving '{node}'",
                        node=scenario_node,
                        rule_id="circular_dependency",
                        context={'cycle_start': node}
                    ))
                    break  # Only report first cycle found

    async def _validate_scenario_relationships(self, ast: ASTNode, result: ValidationResult):
        """Validate relationships within scenarios."""
        scenarios = [node for node in ast.children if node.node_type == ASTNodeType.SCENARIO_DECLARATION]

        for scenario in scenarios:
            if hasattr(scenario, 'properties'):
                # Check emitter-receiver-signal relationships
                emitters = scenario.properties.get('EMITTERS', [])
                receivers = scenario.properties.get('RECEIVERS', [])
                signals = scenario.properties.get('SIGNALS', [])

                if isinstance(emitters, str):
                    emitters = [emitters]
                if isinstance(receivers, str):
                    receivers = [receivers]
                if isinstance(signals, str):
                    signals = [signals]

                # Validate signal-emitter consistency
                for signal_alias in signals:
                    if signal_alias in self.symbol_table:
                        signal_node = self.symbol_table[signal_alias]
                        if hasattr(signal_node, 'properties'):
                            signal_emitter = signal_node.properties.get('EMITTER')
                            if signal_emitter and signal_emitter not in emitters:
                                result.add_issue(ValidationIssue(
                                    severity=ValidationSeverity.WARNING,
                                    category=ValidationCategory.SEMANTICS,
                                    message=f"Signal '{signal_alias}' emitter '{signal_emitter}' not in scenario emitters",
                                    node=scenario,
                                    rule_id="signal_emitter_consistency",
                                    suggestion="Add the emitter to the scenario or change the signal's emitter"
                                ))

    async def _validate_property_consistency(self, ast: ASTNode, result: ValidationResult):
        """Validate consistency of properties across similar entities."""
        # Group entities by type
        emitters = [n for n in self.symbol_table.values() if n.node_type == ASTNodeType.EMITTER_DECLARATION]
        receivers = [n for n in self.symbol_table.values() if n.node_type == ASTNodeType.RECEIVER_DECLARATION]
        signals = [n for n in self.symbol_table.values() if n.node_type == ASTNodeType.SIGNAL_DECLARATION]

        # Check for outlier values in numeric properties
        await self._check_property_outliers(emitters, 'EMITTER', result)
        await self._check_property_outliers(receivers, 'RECEIVER', result)
        await self._check_property_outliers(signals, 'SIGNAL', result)

    async def _check_property_outliers(self, nodes: List[ASTNode], entity_type: str, result: ValidationResult):
        """Check for outlier values in numeric properties."""
        if len(nodes) < 3:
            return

        # Define numeric properties to check
        numeric_props = {
            'EMITTER': ['EXPRESSIVENESS', 'CONTEXT_AWARENESS', 'EMOTIONAL_BASELINE'],
            'RECEIVER': ['OPENNESS', 'COGNITIVE_TOLERANCE'],
            'SIGNAL': ['AMBIGUITY', 'COMPRESSION', 'EMOTIONAL_LOAD']
        }

        props_to_check = numeric_props.get(entity_type, [])

        for prop in props_to_check:
            values = []
            value_nodes = []

            for node in nodes:
                if hasattr(node, 'properties') and prop in node.properties:
                    value = node.properties[prop]
                    if isinstance(value, (int, float)):
                        values.append(value)
                        value_nodes.append(node)

            if len(values) >= 3:
                # Calculate statistics
                mean_val = np.mean(values)
                std_val = np.std(values)

                # Check for outliers (beyond 2 standard deviations)
                for value, node in zip(values, value_nodes):
                    if std_val > 0:
                        z_score = abs(value - mean_val) / std_val
                        if z_score > 2.0:
                            result.add_issue(ValidationIssue(
                                severity=ValidationSeverity.WARNING,
                                category=ValidationCategory.BEST_PRACTICES,
                                message=f"Outlier value {value:.3f} for property '{prop}' in {entity_type.lower()}",
                                node=node,
                                rule_id="property_outlier",
                                suggestion="Consider if this value is intentional or adjust to be closer to the mean",
                                context={
                                    'property': prop,
                                    'value': value,
                                    'mean': mean_val,
                                    'std': std_val,
                                    'z_score': z_score
                                }
                            ))

    def _generate_validation_summary(self, result: ValidationResult):
        """Generate validation summary."""
        result.summary = {
            'total_issues': len(result.issues),
            'errors': len(result.get_issues_by_severity(ValidationSeverity.ERROR)),
            'warnings': len(result.get_issues_by_severity(ValidationSeverity.WARNING)),
            'suggestions': len(result.get_issues_by_severity(ValidationSeverity.SUGGESTION)),
            'is_valid': result.is_valid,
            'categories': {
                category.value: len(result.get_issues_by_category(category))
                for category in ValidationCategory
            },
            'rules_triggered': list(set(issue.rule_id for issue in result.issues if issue.rule_id))
        }

    def get_validation_stats(self) -> Dict[str, Any]:
        """Get validation statistics."""
        return self.stats.copy()

# Validation Rules Implementation

class SyntaxStructureRule(ValidationRule):
    """Validates basic syntax structure."""

    def __init__(self):
        super().__init__("syntax_structure", "Validates basic AST structure and required elements")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        # Check for required properties based on node type
        if node.node_type == ASTNodeType.EMITTER_DECLARATION:
            if not hasattr(node, 'name') or not node.name:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    category=ValidationCategory.SYNTAX,
                    message="Emitter declaration missing name",
                    node=node,
                    rule_id=self.rule_id
                ))

        elif node.node_type == ASTNodeType.RECEIVER_DECLARATION:
            if not hasattr(node, 'name') or not node.name:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    category=ValidationCategory.SYNTAX,
                    message="Receiver declaration missing name",
                    node=node,
                    rule_id=self.rule_id
                ))

        elif node.node_type == ASTNodeType.SIGNAL_DECLARATION:
            if not hasattr(node, 'name') or not node.name:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    category=ValidationCategory.SYNTAX,
                    message="Signal declaration missing name",
                    node=node,
                    rule_id=self.rule_id
                ))

        return issues

class DeclarationCompletenessRule(ValidationRule):
    """Validates completeness of declarations."""

    def __init__(self):
        super().__init__("declaration_completeness", "Ensures declarations have all required components")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        # Check for AS keyword and alias
        if hasattr(node, 'node_type') and node.node_type in [
            ASTNodeType.EMITTER_DECLARATION,
            ASTNodeType.RECEIVER_DECLARATION,
            ASTNodeType.SIGNAL_DECLARATION,
            ASTNodeType.SCENARIO_DECLARATION
        ]:
            if not hasattr(node, 'alias') or not node.alias:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    category=ValidationCategory.SYNTAX,
                    message=f"{node.node_type.value.replace('_DECLARATION', '').lower()} missing alias",
                    node=node,
                    rule_id=self.rule_id,
                    suggestion="Add 'AS <alias>' after the name"
                ))

        return issues

class PropertyFormatRule(ValidationRule):
    """Validates property formatting and syntax."""

    def __init__(self):
        super().__init__("property_format", "Validates property declarations and assignments")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        # Check property assignments
        for child in node.children:
            if child.node_type == ASTNodeType.PROPERTY_ASSIGNMENT:
                prop_node = child
                if hasattr(prop_node, 'key') and not prop_node.key:
                    issues.append(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        category=ValidationCategory.SYNTAX,
                        message="Property assignment missing key",
                        node=prop_node,
                        rule_id=self.rule_id
                    ))

        return issues

class SymbolUniquenessRule(ValidationRule):
    """Validates symbol uniqueness."""

    def __init__(self):
        super().__init__("symbol_uniqueness", "Ensures all symbols have unique names")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        symbol_table = context.get('symbol_table', {})

        # Check current node's symbol
        if hasattr(node, 'alias') and node.alias:
            if list(symbol_table.keys()).count(node.alias) > 1:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    category=ValidationCategory.SEMANTICS,
                    message=f"Symbol '{node.alias}' declared multiple times",
                    node=node,
                    rule_id=self.rule_id
                ))

        return issues

class TypeConsistencyRule(ValidationRule):
    """Validates type consistency."""

    def __init__(self):
        super().__init__("type_consistency", "Ensures consistent use of types across declarations")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        # Type-specific validations
        if node.node_type == ASTNodeType.EMITTER_DECLARATION:
            # Check intent_pool is a list
            if hasattr(node, 'properties') and 'INTENT' in node.properties:
                intent_pool = node.properties['INTENT']
                if not isinstance(intent_pool, list):
                    issues.append(ValidationIssue(
                        severity=ValidationSeverity.ERROR,
                        category=ValidationCategory.TYPE_CHECKING,
                        message="Emitter INTENT property must be a list",
                        node=node,
                        rule_id=self.rule_id,
                        suggestion="Use array syntax: INTENT = [\"intent1\", \"intent2\"]"
                    ))

        return issues

class ReferentialIntegrityRule(ValidationRule):
    """Validates referential integrity."""

    def __init__(self):
        super().__init__("referential_integrity", "Ensures all references are valid")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        symbol_table = context.get('symbol_table', {})

        # Check references in properties
        if hasattr(node, 'properties'):
            for key, value in node.properties.items():
                if isinstance(value, str) and value not in ['true', 'false'] and not value.replace('.', '').replace('-', '').isdigit():
                    # Potential symbol reference
                    if value not in symbol_table:
                        # Allow some known non-symbol strings
                        known_literals = ['EMITTERS', 'RECEIVERS', 'SIGNALS', 'METRICS', 'SNAPSHOTS']
                        if value not in known_literals:
                            issues.append(ValidationIssue(
                                severity=ValidationSeverity.WARNING,
                                category=ValidationCategory.REFERENTIAL_INTEGRITY,
                                message=f"Potential undefined symbol reference '{value}' in property '{key}'",
                                node=node,
                                rule_id=self.rule_id,
                                suggestion="Check if this should reference a declared entity"
                            ))

        return issues

class PropertyTypeRule(ValidationRule):
    """Validates property types."""

    def __init__(self):
        super().__init__("property_type", "Validates property value types")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        expected_types = {
            'EXPRESSIVENESS': (int, float),
            'OPENNESS': (int, float),
            'AMBIGUITY': (int, float),
            'COMPRESSION': (int, float),
            'STEPS': int,
            'FEEDBACK_LOOPS': int
        }

        if hasattr(node, 'properties'):
            for key, value in node.properties.items():
                if key in expected_types:
                    expected_type = expected_types[key]
                    if not isinstance(value, expected_type):
                        issues.append(ValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            category=ValidationCategory.TYPE_CHECKING,
                            message=f"Property '{key}' should be of type {expected_type.__name__}",
                            node=node,
                            rule_id=self.rule_id,
                            suggestion=f"Change value to a {expected_type.__name__}"
                        ))

        return issues

class ValueRangeRule(ValidationRule):
    """Validates value ranges."""

    def __init__(self):
        super().__init__("value_range", "Validates property value ranges")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        range_constraints = {
            'EXPRESSIVENESS': (0.0, 1.0),
            'OPENNESS': (0.0, 1.0),
            'AMBIGUITY': (0.0, 1.0),
            'COMPRESSION': (0.0, 1.0),
            'CONTEXT_AWARENESS': (0.0, 1.0),
            'COGNITIVE_TOLERANCE': (0.0, 1.0),
            'EMOTIONAL_BASELINE': (-1.0, 1.0),
            'EMOTIONAL_LOAD': (-1.0, 1.0),
            'STEPS': (1, 10000),
            'FEEDBACK_LOOPS': (0, 100)
        }

        if hasattr(node, 'properties'):
            for key, value in node.properties.items():
                if key in range_constraints and isinstance(value, (int, float)):
                    min_val, max_val = range_constraints[key]
                    if not (min_val <= value <= max_val):
                        issues.append(ValidationIssue(
                            severity=ValidationSeverity.WARNING,
                            category=ValidationCategory.TYPE_CHECKING,
                            message=f"Property '{key}' value {value} is outside valid range [{min_val}, {max_val}]",
                            node=node,
                            rule_id=self.rule_id,
                            suggestion=f"Adjust value to be within the valid range"
                        ))

        return issues

class ComplexityRule(ValidationRule):
    """Validates complexity constraints."""

    def __init__(self):
        super().__init__("complexity_check", "Validates system complexity constraints")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        # Count entities
        symbol_table = context.get('symbol_table', {})
        entity_counts = {
            'emitters': len([n for n in symbol_table.values() if n.node_type == ASTNodeType.EMITTER_DECLARATION]),
            'receivers': len([n for n in symbol_table.values() if n.node_type == ASTNodeType.RECEIVER_DECLARATION]),
            'signals': len([n for n in symbol_table.values() if n.node_type == ASTNodeType.SIGNAL_DECLARATION]),
            'scenarios': len([n for n in symbol_table.values() if n.node_type == ASTNodeType.SCENARIO_DECLARATION])
        }

        total_entities = sum(entity_counts.values())

        # Performance warnings
        if total_entities > 50:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                category=ValidationCategory.PERFORMANCE,
                message=f"High entity count ({total_entities}) may impact performance",
                node=node,
                rule_id=self.rule_id,
                suggestion="Consider reducing the number of entities or enabling parallel processing"
            ))

        # Complexity warnings for scenarios
        if node.node_type == ASTNodeType.SCENARIO_DECLARATION and hasattr(node, 'properties'):
            steps = node.properties.get('STEPS', 100)
            feedback_loops = node.properties.get('FEEDBACK_LOOPS', 10)

            total_iterations = steps * feedback_loops
            if total_iterations > 10000:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    category=ValidationCategory.PERFORMANCE,
                    message=f"High iteration count ({total_iterations}) may be slow",
                    node=node,
                    rule_id=self.rule_id,
                    suggestion="Consider reducing steps or feedback loops"
                ))

        return issues

class EntityCountRule(ValidationRule):
    """Validates entity count constraints."""

    def __init__(self):
        super().__init__("entity_count", "Validates entity count requirements")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        if node.node_type == ASTNodeType.SCENARIO_DECLARATION:
            # Check minimum entity requirements
            emitters = node.properties.get('EMITTERS', [])
            receivers = node.properties.get('RECEIVERS', [])
            signals = node.properties.get('SIGNALS', [])

            if isinstance(emitters, str):
                emitters = [emitters]
            if isinstance(receivers, str):
                receivers = [receivers]
            if isinstance(signals, str):
                signals = [signals]

            if len(emitters) == 0:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    category=ValidationCategory.SEMANTICS,
                    message="Scenario must include at least one emitter",
                    node=node,
                    rule_id=self.rule_id,
                    suggestion="Add emitters to the scenario: EMITTERS = [\"emitter1\", \"emitter2\"]"
                ))

            if len(receivers) == 0:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.ERROR,
                    category=ValidationCategory.SEMANTICS,
                    message="Scenario must include at least one receiver",
                    node=node,
                    rule_id=self.rule_id,
                    suggestion="Add receivers to the scenario: RECEIVERS = [\"receiver1\", \"receiver2\"]"
                ))

        return issues

class NamingConventionRule(ValidationRule):
    """Validates naming conventions."""

    def __init__(self):
        super().__init__("naming_convention", "Validates naming conventions for entities")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        if hasattr(node, 'alias') and node.alias:
            alias = node.alias

            # Check for reserved words
            reserved_words = ['emitter', 'receiver', 'signal', 'scenario', 'as', 'run', 'export']
            if alias.lower() in reserved_words:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    category=ValidationCategory.BEST_PRACTICES,
                    message=f"Name '{alias}' is a reserved word",
                    node=node,
                    rule_id=self.rule_id,
                    suggestion="Use a different name to avoid confusion"
                ))

            # Check naming pattern
            if not re.match(r'^[a-zA-Z_][a-zA-Z0-9_]*$', alias):
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.WARNING,
                    category=ValidationCategory.BEST_PRACTICES,
                    message=f"Name '{alias}' does not follow naming conventions",
                    node=node,
                    rule_id=self.rule_id,
                    suggestion="Use alphanumeric characters and underscores, starting with letter or underscore"
                ))

        return issues

class DocumentationRule(ValidationRule):
    """Validates documentation requirements."""

    def __init__(self):
        super().__init__("documentation", "Validates documentation completeness")

    async def validate(self, node: ASTNode, context: Dict[str, Any]) -> List[ValidationIssue]:
        issues = []

        # Check for description in scenarios
        if node.node_type == ASTNodeType.SCENARIO_DECLARATION:
            if hasattr(node, 'properties') and 'DESCRIPTION' not in node.properties:
                issues.append(ValidationIssue(
                    severity=ValidationSeverity.SUGGESTION,
                    category=ValidationCategory.BEST_PRACTICES,
                    message="Scenario missing description",
                    node=node,
                    rule_id=self.rule_id,
                    suggestion="Add a DESCRIPTION property to document the scenario purpose"
                ))

        # Check for metadata
        has_metadata = False
        if hasattr(node, 'properties') and 'METADATA' in node.properties:
            metadata = node.properties['METADATA']
            if isinstance(metadata, dict) and metadata:
                has_metadata = True

        if not has_metadata and node.node_type in [
            ASTNodeType.EMITTER_DECLARATION,
            ASTNodeType.RECEIVER_DECLARATION,
            ASTNodeType.SIGNAL_DECLARATION
        ]:
            issues.append(ValidationIssue(
                severity=ValidationSeverity.SUGGESTION,
                category=ValidationCategory.BEST_PRACTICES,
                message=f"{node.node_type.value.replace('_DECLARATION', '').lower()} could benefit from metadata",
                node=node,
                rule_id=self.rule_id,
                suggestion="Add a METADATA property with additional information"
            ))

        return issues

# Convenience functions
async def validate_sfl_ast(ast: ASTNode) -> ValidationResult:
    """Validate SFL AST."""
    validator = SFLValidator()
    return await validator.validate_ast(ast)

async def validate_sfl_tokens(tokens: List[SFLToken]) -> List[Dict[str, Any]]:
    """Validate SFL tokens (legacy function)."""
    # Convert token issues to dict format for compatibility
    issues = []

    # Basic token validation
    consecutive_errors = 0
    for token in tokens:
        if token.token_type == SFLTokenType.ERROR:
            consecutive_errors += 1
            if consecutive_errors >= 3:
                issues.append({
                    'type': 'multiple_errors',
                    'severity': 'error',
                    'message': f'Multiple consecutive errors found starting at line {token.line}'
                })
        else:
            consecutive_errors = 0

    return issues
