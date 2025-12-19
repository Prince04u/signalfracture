"""
SIGNALFRACTURE SFL Parser
Ultra-high complexity parser for Signal Fracture Language (SFL).
Builds Abstract Syntax Tree (AST) from tokenized SFL scripts with full error recovery.
"""

import logging
from typing import List, Dict, Any, Optional, Union
from enum import Enum
from dataclasses import dataclass, field
from abc import ABC, abstractmethod

from .sfl_tokenizer import SFLToken, SFLTokenType, SFLTokenizerError

logger = logging.getLogger(__name__)

class ASTNodeType(Enum):
    """Types of AST nodes."""
    PROGRAM = "PROGRAM"
    EMITTER_DECLARATION = "EMITTER_DECLARATION"
    RECEIVER_DECLARATION = "RECEIVER_DECLARATION"
    SIGNAL_DECLARATION = "SIGNAL_DECLARATION"
    SCENARIO_DECLARATION = "SCENARIO_DECLARATION"
    PROPERTY_ASSIGNMENT = "PROPERTY_ASSIGNMENT"
    ARRAY_LITERAL = "ARRAY_LITERAL"
    OBJECT_LITERAL = "OBJECT_LITERAL"
    RUN_BLOCK = "RUN_BLOCK"
    EXPORT_BLOCK = "EXPORT_BLOCK"
    IDENTIFIER = "IDENTIFIER"
    LITERAL = "LITERAL"

@dataclass
class ASTNode:
    """Base AST node."""
    node_type: ASTNodeType
    token: Optional[SFLToken] = None
    children: List['ASTNode'] = field(default_factory=list)
    properties: Dict[str, Any] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)

    def add_child(self, child: 'ASTNode'):
        """Add a child node."""
        self.children.append(child)

    def get_child_by_type(self, node_type: ASTNodeType) -> Optional['ASTNode']:
        """Get first child of specific type."""
        for child in self.children:
            if child.node_type == node_type:
                return child
        return None

    def get_children_by_type(self, node_type: ASTNodeType) -> List['ASTNode']:
        """Get all children of specific type."""
        return [child for child in self.children if child.node_type == node_type]

    def to_dict(self) -> Dict[str, Any]:
        """Convert AST node to dictionary representation."""
        return {
            'type': self.node_type.value,
            'token': self.token.lexeme if self.token else None,
            'properties': self.properties,
            'children': [child.to_dict() for child in self.children],
            'metadata': self.metadata
        }

@dataclass
class ProgramNode(ASTNode):
    """Root program node."""
    declarations: List[ASTNode] = field(default_factory=list)

@dataclass
class DeclarationNode(ASTNode):
    """Base declaration node."""
    name: str = ""
    alias: str = ""
    properties: Dict[str, Any] = field(default_factory=dict)

@dataclass
class PropertyNode(ASTNode):
    """Property assignment node."""
    key: str = ""
    value: Any = None

@dataclass
class LiteralNode(ASTNode):
    """Literal value node."""
    value: Any = None
    value_type: str = ""

class SFLParseError(Exception):
    """Exception raised for parsing errors."""
    def __init__(self, message: str, token: Optional[SFLToken] = None, expected: Optional[List[SFLTokenType]] = None):
        self.message = message
        self.token = token
        self.expected = expected or []
        self.line = token.line if token else 0
        self.column = token.column if token else 0

        error_msg = f"SFL Parse Error"
        if token:
            error_msg += f" at line {self.line}, column {self.column}"
        error_msg += f": {message}"
        if expected:
            error_msg += f" (expected: {[t.value for t in expected]})"

        super().__init__(error_msg)

class SFLParser:
    """Parser for Signal Fracture Language (SFL)."""

    def __init__(self, tokens: List[SFLToken]):
        self.tokens = tokens
        self.current = 0
        self.errors: List[SFLParseError] = []

        # Parse tree
        self.ast: Optional[ASTNode] = None

        # Parsing statistics
        self.stats = {
            'total_tokens': len(tokens),
            'tokens_consumed': 0,
            'nodes_created': 0,
            'parse_errors': 0,
            'backtracks': 0,
            'recovery_attempts': 0
        }

    def parse(self) -> ASTNode:
        """Parse tokens into AST."""
        try:
            self.ast = self._parse_program()

            # Check for any unconsumed tokens
            if not self._is_at_end() and self._peek().token_type != SFLTokenType.EOF:
                self._add_error("Unexpected tokens at end of input", self._peek())

        except Exception as e:
            logger.error(f"Parse failed: {e}")
            self._add_error(f"Parse failed: {str(e)}")

        self.stats['tokens_consumed'] = self.current
        self.stats['parse_errors'] = len(self.errors)

        return self.ast or ASTNode(ASTNodeType.PROGRAM)

    def _parse_program(self) -> ProgramNode:
        """Parse the root program."""
        program = ProgramNode(ASTNodeType.PROGRAM)

        while not self._is_at_end():
            try:
                # Skip whitespace and comments
                self._skip_whitespace()

                if self._is_at_end():
                    break

                # Parse declarations
                declaration = self._parse_declaration()
                if declaration:
                    program.add_child(declaration)
                    program.declarations.append(declaration)
                    self.stats['nodes_created'] += 1

            except SFLParseError as e:
                self.errors.append(e)
                # Attempt error recovery
                if not self._recover_from_error():
                    break

        return program

    def _parse_declaration(self) -> Optional[DeclarationNode]:
        """Parse a declaration (emitter, receiver, signal, or scenario)."""
        token = self._peek()

        if token.token_type == SFLTokenType.EMITTER:
            return self._parse_emitter_declaration()
        elif token.token_type == SFLTokenType.RECEIVER:
            return self._parse_receiver_declaration()
        elif token.token_type == SFLTokenType.SIGNAL:
            return self._parse_signal_declaration()
        elif token.token_type == SFLTokenType.SCENARIO:
            return self._parse_scenario_declaration()
        else:
            self._add_error("Expected declaration", token, [
                SFLTokenType.EMITTER, SFLTokenType.RECEIVER,
                SFLTokenType.SIGNAL, SFLTokenType.SCENARIO
            ])
            return None

    def _parse_emitter_declaration(self) -> Optional[DeclarationNode]:
        """Parse emitter declaration."""
        # EMITTER "name" AS alias { properties }
        self._consume(SFLTokenType.EMITTER)

        # Parse name
        name_token = self._consume(SFLTokenType.STRING_LITERAL)
        if not name_token:
            return None

        name = name_token.literal or name_token.lexeme.strip('"')

        # Parse AS keyword
        if not self._consume(SFLTokenType.AS):
            return None

        # Parse alias
        alias_token = self._consume(SFLTokenType.IDENTIFIER)
        if not alias_token:
            return None

        alias = alias_token.lexeme

        # Parse properties block
        properties = self._parse_property_block()

        declaration = DeclarationNode(
            ASTNodeType.EMITTER_DECLARATION,
            token=name_token,
            name=name,
            alias=alias,
            properties=properties
        )

        return declaration

    def _parse_receiver_declaration(self) -> Optional[DeclarationNode]:
        """Parse receiver declaration."""
        # RECEIVER "name" AS alias { properties }
        self._consume(SFLTokenType.RECEIVER)

        # Parse name
        name_token = self._consume(SFLTokenType.STRING_LITERAL)
        if not name_token:
            return None

        name = name_token.literal or name_token.lexeme.strip('"')

        # Parse AS keyword
        if not self._consume(SFLTokenType.AS):
            return None

        # Parse alias
        alias_token = self._consume(SFLTokenType.IDENTIFIER)
        if not alias_token:
            return None

        alias = alias_token.lexeme

        # Parse properties block
        properties = self._parse_property_block()

        declaration = DeclarationNode(
            ASTNodeType.RECEIVER_DECLARATION,
            token=name_token,
            name=name,
            alias=alias,
            properties=properties
        )

        return declaration

    def _parse_signal_declaration(self) -> Optional[DeclarationNode]:
        """Parse signal declaration."""
        # SIGNAL "name" AS alias { properties }
        self._consume(SFLTokenType.SIGNAL)

        # Parse name
        name_token = self._consume(SFLTokenType.STRING_LITERAL)
        if not name_token:
            return None

        name = name_token.literal or name_token.lexeme.strip('"')

        # Parse AS keyword
        if not self._consume(SFLTokenType.AS):
            return None

        # Parse alias
        alias_token = self._consume(SFLTokenType.IDENTIFIER)
        if not alias_token:
            return None

        alias = alias_token.lexeme

        # Parse properties block
        properties = self._parse_property_block()

        declaration = DeclarationNode(
            ASTNodeType.SIGNAL_DECLARATION,
            token=name_token,
            name=name,
            alias=alias,
            properties=properties
        )

        return declaration

    def _parse_scenario_declaration(self) -> Optional[DeclarationNode]:
        """Parse scenario declaration."""
        # SCENARIO "name" AS alias { properties }
        self._consume(SFLTokenType.SCENARIO)

        # Parse name
        name_token = self._consume(SFLTokenType.STRING_LITERAL)
        if not name_token:
            return None

        name = name_token.literal or name_token.lexeme.strip('"')

        # Parse AS keyword
        if not self._consume(SFLTokenType.AS):
            return None

        # Parse alias
        alias_token = self._consume(SFLTokenType.IDENTIFIER)
        if not alias_token:
            return None

        alias = alias_token.lexeme

        # Parse scenario block (can contain RUN and EXPORT blocks)
        scenario_node = DeclarationNode(
            ASTNodeType.SCENARIO_DECLARATION,
            token=name_token,
            name=name,
            alias=alias
        )

        # Parse opening brace
        if not self._consume(SFLTokenType.LBRACE):
            return None

        # Parse scenario properties and blocks
        while not self._check(SFLTokenType.RBRACE) and not self._is_at_end():
            if self._check(SFLTokenType.RUN):
                run_block = self._parse_run_block()
                if run_block:
                    scenario_node.add_child(run_block)
            elif self._check(SFLTokenType.EXPORT):
                export_block = self._parse_export_block()
                if export_block:
                    scenario_node.add_child(export_block)
            else:
                # Parse regular properties
                property_node = self._parse_property()
                if property_node:
                    scenario_node.add_child(property_node)

        # Parse closing brace
        if not self._consume(SFLTokenType.RBRACE):
            return None

        return scenario_node

    def _parse_property_block(self) -> Dict[str, Any]:
        """Parse a property block { key = value; ... }."""
        properties = {}

        # Parse opening brace
        if not self._consume(SFLTokenType.LBRACE):
            return properties

        # Parse properties
        while not self._check(SFLTokenType.RBRACE) and not self._is_at_end():
            property_node = self._parse_property()
            if property_node:
                key = property_node.properties.get('key')
                value = property_node.properties.get('value')
                if key:
                    properties[key] = value

        # Parse closing brace
        self._consume(SFLTokenType.RBRACE)  # Don't fail if missing, for error recovery

        return properties

    def _parse_property(self) -> Optional[PropertyNode]:
        """Parse a single property assignment."""
        # key = value;
        key_token = self._consume(SFLTokenType.IDENTIFIER)
        if not key_token:
            return None

        key = key_token.lexeme

        if not self._consume(SFLTokenType.EQUALS):
            return None

        value = self._parse_value()

        # Optional semicolon
        self._consume(SFLTokenType.SEMICOLON)

        property_node = PropertyNode(
            ASTNodeType.PROPERTY_ASSIGNMENT,
            token=key_token,
            key=key,
            value=value
        )

        return property_node

    def _parse_value(self) -> Any:
        """Parse a value (literal, array, or object)."""
        token = self._peek()

        if token.token_type == SFLTokenType.STRING_LITERAL:
            self._advance()
            return token.literal or token.lexeme.strip('"')
        elif token.token_type == SFLTokenType.NUMBER_LITERAL:
            self._advance()
            return token.literal
        elif token.token_type == SFLTokenType.BOOLEAN_LITERAL:
            self._advance()
            return token.literal
        elif token.token_type == SFLTokenType.IDENTIFIER:
            # Could be an identifier reference
            self._advance()
            return token.lexeme
        elif token.token_type == SFLTokenType.LBRACKET:
            return self._parse_array()
        elif token.token_type == SFLTokenType.LBRACE:
            return self._parse_object()
        else:
            self._add_error("Expected value", token)
            return None

    def _parse_array(self) -> List[Any]:
        """Parse an array literal [value1, value2, ...]."""
        array = []

        # Parse opening bracket
        if not self._consume(SFLTokenType.LBRACKET):
            return array

        # Parse array elements
        while not self._check(SFLTokenType.RBRACKET) and not self._is_at_end():
            value = self._parse_value()
            if value is not None:
                array.append(value)

            # Optional comma
            self._consume(SFLTokenType.COMMA)

        # Parse closing bracket
        self._consume(SFLTokenType.RBRACKET)

        return array

    def _parse_object(self) -> Dict[str, Any]:
        """Parse an object literal {key: value, ...}."""
        obj = {}

        # Parse opening brace
        if not self._consume(SFLTokenType.LBRACE):
            return obj

        # Parse object properties
        while not self._check(SFLTokenType.RBRACE) and not self._is_at_end():
            # Parse key
            key_token = self._consume(SFLTokenType.IDENTIFIER)
            if not key_token:
                break

            key = key_token.lexeme

            # Parse colon
            if not self._consume(SFLTokenType.COLON):
                break

            # Parse value
            value = self._parse_value()
            if value is not None:
                obj[key] = value

            # Optional comma
            self._consume(SFLTokenType.COMMA)

        # Parse closing brace
        self._consume(SFLTokenType.RBRACE)

        return obj

    def _parse_run_block(self) -> Optional[ASTNode]:
        """Parse a RUN block."""
        # RUN { properties }
        run_token = self._consume(SFLTokenType.RUN)
        if not run_token:
            return None

        properties = self._parse_property_block()

        run_node = ASTNode(
            ASTNodeType.RUN_BLOCK,
            token=run_token,
            properties=properties
        )

        return run_node

    def _parse_export_block(self) -> Optional[ASTNode]:
        """Parse an EXPORT block."""
        # EXPORT { properties }
        export_token = self._consume(SFLTokenType.EXPORT)
        if not export_token:
            return None

        properties = self._parse_property_block()

        export_node = ASTNode(
            ASTNodeType.EXPORT_BLOCK,
            token=export_token,
            properties=properties
        )

        return export_node

    def _consume(self, token_type: SFLTokenType) -> Optional[SFLToken]:
        """Consume a token of the expected type."""
        if self._check(token_type):
            return self._advance()
        else:
            self._add_error(f"Expected {token_type.value}", self._peek(), [token_type])
            return None

    def _check(self, token_type: SFLTokenType) -> bool:
        """Check if the current token is of the expected type."""
        if self._is_at_end():
            return False
        return self._peek().token_type == token_type

    def _advance(self) -> SFLToken:
        """Advance to the next token."""
        if not self._is_at_end():
            self.current += 1
        return self._previous()

    def _peek(self) -> SFLToken:
        """Peek at the current token."""
        return self.tokens[self.current]

    def _previous(self) -> SFLToken:
        """Get the previously consumed token."""
        return self.tokens[self.current - 1]

    def _is_at_end(self) -> bool:
        """Check if we've reached the end of tokens."""
        return self.current >= len(self.tokens) or self._peek().token_type == SFLTokenType.EOF

    def _skip_whitespace(self):
        """Skip whitespace tokens."""
        while not self._is_at_end() and self._peek().token_type in [SFLTokenType.WHITESPACE, SFLTokenType.COMMENT]:
            self._advance()

    def _add_error(self, message: str, token: Optional[SFLToken] = None, expected: Optional[List[SFLTokenType]] = None):
        """Add a parse error."""
        error = SFLParseError(message, token, expected)
        self.errors.append(error)

    def _recover_from_error(self) -> bool:
        """Attempt error recovery by skipping to a safe point."""
        self.stats['recovery_attempts'] += 1

        # Skip to next declaration keyword or brace
        while not self._is_at_end():
            token = self._peek()

            if token.token_type in [
                SFLTokenType.EMITTER, SFLTokenType.RECEIVER,
                SFLTokenType.SIGNAL, SFLTokenType.SCENARIO,
                SFLTokenType.RBRACE
            ]:
                # Found a safe recovery point
                return True

            self._advance()

        return False

    def get_parse_stats(self) -> Dict[str, Any]:
        """Get parsing statistics."""
        return self.stats.copy()

    def get_parse_errors(self) -> List[SFLParseError]:
        """Get parsing errors."""
        return self.errors.copy()

    def get_ast_summary(self) -> Dict[str, Any]:
        """Get summary of the parsed AST."""
        if not self.ast:
            return {'nodes': 0, 'declarations': 0, 'errors': len(self.errors)}

        def count_nodes(node: ASTNode) -> int:
            count = 1
            for child in node.children:
                count += count_nodes(child)
            return count

        declarations = 0
        if hasattr(self.ast, 'declarations'):
            declarations = len(self.ast.declarations)

        return {
            'total_nodes': count_nodes(self.ast) if self.ast else 0,
            'declarations': declarations,
            'parse_errors': len(self.errors),
            'tokens_consumed': self.stats['tokens_consumed']
        }

# Convenience functions
def parse_sfl_tokens(tokens: List[SFLToken]) -> ASTNode:
    """Parse SFL tokens into AST."""
    parser = SFLParser(tokens)
    return parser.parse()

def get_parse_errors(ast: ASTNode) -> List[SFLParseError]:
    """Get parsing errors from AST (if parser stored them)."""
    # This would need to be modified if we want to track errors in the AST
    return []

def validate_ast(ast: ASTNode) -> List[Dict[str, Any]]:
    """Validate the AST structure."""
    issues = []

    def validate_node(node: ASTNode, path: str = ""):
        current_path = f"{path}/{node.node_type.value}" if path else node.node_type.value

        # Check for required properties based on node type
        if node.node_type == ASTNodeType.EMITTER_DECLARATION:
            if not hasattr(node, 'name') or not node.name:
                issues.append({
                    'type': 'missing_property',
                    'severity': 'error',
                    'message': 'Emitter declaration missing name',
                    'path': current_path
                })
        elif node.node_type == ASTNodeType.RECEIVER_DECLARATION:
            if not hasattr(node, 'name') or not node.name:
                issues.append({
                    'type': 'missing_property',
                    'severity': 'error',
                    'message': 'Receiver declaration missing name',
                    'path': current_path
                })
        elif node.node_type == ASTNodeType.SIGNAL_DECLARATION:
            if not hasattr(node, 'name') or not node.name:
                issues.append({
                    'type': 'missing_property',
                    'severity': 'error',
                    'message': 'Signal declaration missing name',
                    'path': current_path
                })
        elif node.node_type == ASTNodeType.SCENARIO_DECLARATION:
            if not hasattr(node, 'name') or not node.name:
                issues.append({
                    'type': 'missing_property',
                    'severity': 'error',
                    'message': 'Scenario declaration missing name',
                    'path': current_path
                })

        # Recursively validate children
        for child in node.children:
            validate_node(child, current_path)

    if ast:
        validate_node(ast)

    return issues
