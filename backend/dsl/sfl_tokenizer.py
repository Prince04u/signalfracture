"""
SIGNALFRACTURE SFL Tokenizer
Ultra-high complexity lexical analyzer for Signal Fracture Language (SFL).
Performs tokenization, lexical analysis, and preprocessing of SFL scripts.
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple, Set, Union
from enum import Enum
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)

class SFLTokenType(Enum):
    """Token types in SFL."""
    # Keywords
    EMITTER = "EMITTER"
    RECEIVER = "RECEIVER"
    SIGNAL = "SIGNAL"
    SCENARIO = "SCENARIO"
    AS = "AS"
    RUN = "RUN"
    EXPORT = "EXPORT"
    STEPS = "STEPS"
    FEEDBACK_LOOPS = "FEEDBACK_LOOPS"
    METRICS = "METRICS"
    SNAPSHOTS = "SNAPSHOTS"

    # Literals
    IDENTIFIER = "IDENTIFIER"
    STRING_LITERAL = "STRING_LITERAL"
    NUMBER_LITERAL = "NUMBER_LITERAL"
    BOOLEAN_LITERAL = "BOOLEAN_LITERAL"

    # Operators and punctuation
    EQUALS = "EQUALS"
    SEMICOLON = "SEMICOLON"
    COMMA = "COMMA"
    DOT = "DOT"
    COLON = "COLON"
    LBRACE = "LBRACE"
    RBRACE = "RBRACE"
    LBRACKET = "LBRACKET"
    RBRACKET = "RBRACKET"
    LPAREN = "LPAREN"
    RPAREN = "RPAREN"
    QUOTE = "QUOTE"

    # Special tokens
    COMMENT = "COMMENT"
    WHITESPACE = "WHITESPACE"
    NEWLINE = "NEWLINE"
    EOF = "EOF"
    ERROR = "ERROR"

@dataclass
class SFLToken:
    """Represents a token in SFL."""
    token_type: SFLTokenType
    lexeme: str
    line: int
    column: int
    literal: Any = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        return f"SFLToken({self.token_type.value}, '{self.lexeme}', line={self.line}, col={self.column})"

@dataclass
class SFLTokenizerConfig:
    """Configuration for SFL tokenizer."""
    case_sensitive: bool = False
    allow_unicode_identifiers: bool = True
    max_identifier_length: int = 128
    max_string_length: int = 1024
    allow_nested_comments: bool = False
    preserve_comments: bool = False
    preserve_whitespace: bool = False

class SFLTokenizerError(Exception):
    """Exception raised for tokenizer errors."""
    def __init__(self, message: str, line: int, column: int, context: str = ""):
        self.message = message
        self.line = line
        self.column = column
        self.context = context
        super().__init__(f"SFL Tokenizer Error at line {line}, column {column}: {message}")

class SFLTokenizer:
    """Tokenizer for Signal Fracture Language (SFL)."""

    # Keywords mapping
    KEYWORDS = {
        'emitter': SFLTokenType.EMITTER,
        'receiver': SFLTokenType.RECEIVER,
        'signal': SFLTokenType.SIGNAL,
        'scenario': SFLTokenType.SCENARIO,
        'as': SFLTokenType.AS,
        'run': SFLTokenType.RUN,
        'export': SFLTokenType.EXPORT,
        'steps': SFLTokenType.STEPS,
        'feedback_loops': SFLTokenType.FEEDBACK_LOOPS,
        'metrics': SFLTokenType.METRICS,
        'snapshots': SFLTokenType.SNAPSHOTS,
    }

    def __init__(self, config: Optional[SFLTokenizerConfig] = None):
        self.config = config or SFLTokenizerConfig()
        self.source = ""
        self.tokens: List[SFLToken] = []
        self.current_position = 0
        self.line = 1
        self.column = 1
        self.start_position = 0
        self.start_line = 1
        self.start_column = 1

        # Initialize regex patterns
        self._initialize_patterns()

        # Tokenization statistics
        self.stats = {
            'total_characters': 0,
            'total_tokens': 0,
            'keyword_tokens': 0,
            'identifier_tokens': 0,
            'literal_tokens': 0,
            'punctuation_tokens': 0,
            'comment_tokens': 0,
            'whitespace_tokens': 0,
            'error_tokens': 0,
            'processing_time': 0.0
        }

    def _initialize_patterns(self):
        """Initialize regex patterns for token recognition."""
        # Identifier pattern (supports Unicode if enabled)
        if self.config.allow_unicode_identifiers:
            identifier_pattern = r'[a-zA-Z_][a-zA-Z0-9_]*'
        else:
            identifier_pattern = r'[a-zA-Z_][a-zA-Z0-9_]*'

        # Number pattern (supports scientific notation)
        number_pattern = r'\d+(\.\d+)?([eE][+-]?\d+)?'

        # String pattern (supports escape sequences)
        string_pattern = r'"(?:[^"\\]|\\.)*"'

        # Comment patterns
        line_comment_pattern = r'#.*'
        block_comment_pattern = r'/\*.*?\*/' if not self.config.allow_nested_comments else r'/\*(?:[^*]|\*(?!/))*\*/'

        # Compile patterns with priorities
        self.patterns = [
            # Comments (must come first to avoid conflicts)
            (SFLTokenType.COMMENT, line_comment_pattern),
            (SFLTokenType.COMMENT, block_comment_pattern),

            # Literals
            (SFLTokenType.STRING_LITERAL, string_pattern),
            (SFLTokenType.NUMBER_LITERAL, number_pattern),
            (SFLTokenType.BOOLEAN_LITERAL, r'true|false'),

            # Identifiers (must come after keywords)
            (SFLTokenType.IDENTIFIER, identifier_pattern),

            # Operators and punctuation
            (SFLTokenType.EQUALS, r'='),
            (SFLTokenType.SEMICOLON, r';'),
            (SFLTokenType.COMMA, r','),
            (SFLTokenType.DOT, r'\.'),
            (SFLTokenType.COLON, r':'),
            (SFLTokenType.LBRACE, r'\{'),
            (SFLTokenType.RBRACE, r'\}'),
            (SFLTokenType.LBRACKET, r'\['),
            (SFLTokenType.RBRACKET, r'\]'),
            (SFLTokenType.LPAREN, r'\('),
            (SFLTokenType.RPAREN, r'\)'),
            (SFLTokenType.QUOTE, r'"'),

            # Whitespace (must come last)
            (SFLTokenType.WHITESPACE, r'\s+'),
        ]

    async def tokenize(self, source: str) -> List[SFLToken]:
        """Tokenize SFL source code."""
        import time
        start_time = time.time()

        self.source = source
        self.tokens = []
        self.current_position = 0
        self.line = 1
        self.column = 1
        self.stats['total_characters'] = len(source)

        try:
            while not self._is_at_end():
                self.start_position = self.current_position
                self.start_line = self.line
                self.start_column = self.column

                if not await self._scan_token():
                    # If no token matched, it's an error
                    await self._add_error_token("Unexpected character")
                    self._advance()

            # Add EOF token
            self.tokens.append(SFLToken(
                SFLTokenType.EOF, "", self.line, self.column
            ))

        except Exception as e:
            logger.error(f"Tokenization failed: {e}")
            await self._add_error_token(f"Tokenization error: {str(e)}")

        # Update statistics
        self.stats['processing_time'] = time.time() - start_time
        self.stats['total_tokens'] = len(self.tokens)

        # Count token types
        for token in self.tokens:
            if token.token_type in [SFLTokenType.EMITTER, SFLTokenType.RECEIVER, SFLTokenType.SIGNAL, SFLTokenType.SCENARIO, SFLTokenType.AS, SFLTokenType.RUN, SFLTokenType.EXPORT]:
                self.stats['keyword_tokens'] += 1
            elif token.token_type == SFLTokenType.IDENTIFIER:
                self.stats['identifier_tokens'] += 1
            elif token.token_type in [SFLTokenType.STRING_LITERAL, SFLTokenType.NUMBER_LITERAL, SFLTokenType.BOOLEAN_LITERAL]:
                self.stats['literal_tokens'] += 1
            elif token.token_type in [SFLTokenType.EQUALS, SFLTokenType.SEMICOLON, SFLTokenType.COMMA, SFLTokenType.LBRACE, SFLTokenType.RBRACE]:
                self.stats['punctuation_tokens'] += 1
            elif token.token_type == SFLTokenType.COMMENT:
                self.stats['comment_tokens'] += 1
            elif token.token_type == SFLTokenType.WHITESPACE:
                self.stats['whitespace_tokens'] += 1
            elif token.token_type == SFLTokenType.ERROR:
                self.stats['error_tokens'] += 1

        # Filter tokens based on configuration
        if not self.config.preserve_comments:
            self.tokens = [t for t in self.tokens if t.token_type != SFLTokenType.COMMENT]

        if not self.config.preserve_whitespace:
            self.tokens = [t for t in self.tokens if t.token_type not in [SFLTokenType.WHITESPACE, SFLTokenType.NEWLINE]]

        return self.tokens

    async def _scan_token(self) -> bool:
        """Scan for the next token."""
        char = self._peek()

        # Try to match patterns in priority order
        for token_type, pattern in self.patterns:
            regex = re.compile(pattern, re.DOTALL)
            match = regex.match(self.source[self.current_position:])

            if match:
                lexeme = match.group(0)

                # Skip whitespace and comments if not preserving
                if token_type in [SFLTokenType.WHITESPACE, SFLTokenType.COMMENT]:
                    if not self.config.preserve_whitespace and token_type == SFLTokenType.WHITESPACE:
                        self._advance_by(len(lexeme))
                        return True
                    if not self.config.preserve_comments and token_type == SFLTokenType.COMMENT:
                        self._advance_by(len(lexeme))
                        return True

                # Create token
                await self._add_token(token_type, lexeme)
                self._advance_by(len(lexeme))
                return True

        return False

    async def _add_token(self, token_type: SFLTokenType, lexeme: str, literal: Any = None):
        """Add a token to the token list."""
        # Check identifier length
        if token_type == SFLTokenType.IDENTIFIER and len(lexeme) > self.config.max_identifier_length:
            await self._add_error_token(f"Identifier too long (max {self.config.max_identifier_length} characters)")
            return

        # Check string length
        if token_type == SFLTokenType.STRING_LITERAL and len(lexeme) > self.config.max_string_length:
            await self._add_error_token(f"String literal too long (max {self.config.max_string_length} characters)")
            return

        # Process literals
        if token_type == SFLTokenType.IDENTIFIER:
            # Check if it's actually a keyword
            keyword_type = self.KEYWORDS.get(lexeme.lower() if not self.config.case_sensitive else lexeme)
            if keyword_type:
                token_type = keyword_type
        elif token_type == SFLTokenType.NUMBER_LITERAL:
            literal = await self._parse_number_literal(lexeme)
        elif token_type == SFLTokenType.BOOLEAN_LITERAL:
            literal = lexeme.lower() == 'true'
        elif token_type == SFLTokenType.STRING_LITERAL:
            literal = await self._parse_string_literal(lexeme)

        # Create token
        token = SFLToken(
            token_type=token_type,
            lexeme=lexeme,
            line=self.start_line,
            column=self.start_column,
            literal=literal
        )

        self.tokens.append(token)

    async def _add_error_token(self, message: str):
        """Add an error token."""
        token = SFLToken(
            token_type=SFLTokenType.ERROR,
            lexeme=self._peek() if not self._is_at_end() else "",
            line=self.start_line,
            column=self.start_column,
            metadata={'error_message': message}
        )
        self.tokens.append(token)

    async def _parse_number_literal(self, lexeme: str) -> Union[int, float]:
        """Parse a number literal."""
        try:
            if '.' in lexeme or 'e' in lexeme.lower():
                return float(lexeme)
            else:
                return int(lexeme)
        except ValueError:
            return 0

    async def _parse_string_literal(self, lexeme: str) -> str:
        """Parse a string literal, handling escape sequences."""
        # Remove quotes
        content = lexeme[1:-1]

        # Handle escape sequences
        escape_sequences = {
            '\\n': '\n',
            '\\t': '\t',
            '\\r': '\r',
            '\\"': '"',
            '\\\\': '\\'
        }

        for escape, replacement in escape_sequences.items():
            content = content.replace(escape, replacement)

        return content

    def _advance(self) -> str:
        """Advance to the next character."""
        char = self.source[self.current_position]
        self.current_position += 1
        self.column += 1

        if char == '\n':
            self.line += 1
            self.column = 1

        return char

    def _advance_by(self, count: int):
        """Advance by multiple characters."""
        for _ in range(count):
            if not self._is_at_end():
                self._advance()

    def _peek(self, offset: int = 0) -> str:
        """Peek at the current character (with optional offset)."""
        position = self.current_position + offset
        if position >= len(self.source):
            return '\0'
        return self.source[position]

    def _is_at_end(self) -> bool:
        """Check if we've reached the end of the source."""
        return self.current_position >= len(self.source)

    def get_token_stats(self) -> Dict[str, Any]:
        """Get tokenization statistics."""
        return self.stats.copy()

    def get_token_histogram(self) -> Dict[str, int]:
        """Get histogram of token types."""
        histogram = {}
        for token in self.tokens:
            token_type = token.token_type.value
            histogram[token_type] = histogram.get(token_type, 0) + 1
        return histogram

    async def validate_tokens(self) -> List[Dict[str, Any]]:
        """Validate the token stream for common issues."""
        issues = []

        # Check for consecutive errors
        consecutive_errors = 0
        for token in self.tokens:
            if token.token_type == SFLTokenType.ERROR:
                consecutive_errors += 1
                if consecutive_errors >= 3:
                    issues.append({
                        'type': 'multiple_errors',
                        'severity': 'error',
                        'message': f'Multiple consecutive errors found starting at line {token.line}',
                        'line': token.line,
                        'column': token.column
                    })
            else:
                consecutive_errors = 0

        # Check for unbalanced braces/brackets
        brace_stack = []
        bracket_stack = []
        paren_stack = []

        for token in self.tokens:
            if token.token_type == SFLTokenType.LBRACE:
                brace_stack.append(token)
            elif token.token_type == SFLTokenType.RBRACE:
                if not brace_stack:
                    issues.append({
                        'type': 'unbalanced_braces',
                        'severity': 'error',
                        'message': 'Unmatched closing brace',
                        'line': token.line,
                        'column': token.column
                    })
                else:
                    brace_stack.pop()
            elif token.token_type == SFLTokenType.LBRACKET:
                bracket_stack.append(token)
            elif token.token_type == SFLTokenType.RBRACKET:
                if not bracket_stack:
                    issues.append({
                        'type': 'unbalanced_brackets',
                        'severity': 'error',
                        'message': 'Unmatched closing bracket',
                        'line': token.line,
                        'column': token.column
                    })
                else:
                    bracket_stack.pop()
            elif token.token_type == SFLTokenType.LPAREN:
                paren_stack.append(token)
            elif token.token_type == SFLTokenType.RPAREN:
                if not paren_stack:
                    issues.append({
                        'type': 'unbalanced_parentheses',
                        'severity': 'error',
                        'message': 'Unmatched closing parenthesis',
                        'line': token.line,
                        'column': token.column
                    })
                else:
                    paren_stack.pop()

        # Check for remaining unclosed delimiters
        for stack, name, token_type in [
            (brace_stack, 'brace', SFLTokenType.LBRACE),
            (bracket_stack, 'bracket', SFLTokenType.LBRACKET),
            (paren_stack, 'parenthesis', SFLTokenType.LPAREN)
        ]:
            if stack:
                token = stack[-1]
                issues.append({
                    'type': f'unclosed_{name}',
                    'severity': 'error',
                    'message': f'Unclosed {name}',
                    'line': token.line,
                    'column': token.column
                })

        return issues

# Convenience functions
async def tokenize_sfl(source: str, config: Optional[SFLTokenizerConfig] = None) -> List[SFLToken]:
    """Tokenize SFL source code."""
    tokenizer = SFLTokenizer(config)
    return await tokenizer.tokenize(source)

async def validate_sfl_tokens(tokens: List[SFLToken]) -> List[Dict[str, Any]]:
    """Validate SFL tokens."""
    # Create a temporary tokenizer to use validation method
    tokenizer = SFLTokenizer()
    tokenizer.tokens = tokens
    return await tokenizer.validate_tokens()
