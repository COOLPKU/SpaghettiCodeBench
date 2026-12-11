/* Independent Mini language reference: lexer, AST parser, lexical evaluator.
 * All source is parsed before execution. Aggregate copies are shallow, aliases
 * share aggregate identity, and closures retain their lexical environments.
 */
#include <ctype.h>
#include <inttypes.h>
#include <limits.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void fail(int line, const char *message) {
    fprintf(stderr, "error at line %d: %s\n", line, message);
    exit(1);
}

/* Program-lifetime arena: ASTs, lexical cells and values have one owner. */
typedef struct Arena {
    struct Arena *next;
    size_t used, capacity;
    max_align_t data[];
} Arena;
static Arena *arena;

static void *allocate(size_t size) {
    size_t alignment = _Alignof(max_align_t);
    if (size > SIZE_MAX - alignment) fail(1, "allocation size overflow");
    size = (size + alignment - 1) / alignment * alignment;
    if (!arena || size > arena->capacity - arena->used) {
        size_t capacity = size > 16384 ? size : 16384;
        if (capacity > SIZE_MAX - sizeof(Arena)) fail(1, "allocation size overflow");
        Arena *block = malloc(sizeof(Arena) + capacity);
        if (!block) fail(1, "out of memory");
        block->next = arena;
        block->used = 0;
        block->capacity = capacity;
        arena = block;
    }
    void *result = (char *)arena->data + arena->used;
    arena->used += size;
    memset(result, 0, size);
    return result;
}

static char *copy_text(const char *text, size_t length) {
    char *result = allocate(length + 1);
    memcpy(result, text, length);
    return result;
}

static void release_arena(void) {
    while (arena) {
        Arena *next = arena->next;
        free(arena);
        arena = next;
    }
}

enum TokenKind {
    T_EOF = 256, T_INT, T_NAME, T_PRINT,
    T_LET,
    T_STRING,
    T_TRUE, T_FALSE,
    T_EQ, T_NE, T_LE, T_GE,
    T_IF, T_ELSE,
    T_WHILE,
    T_FOR,
    T_BREAK,
    T_CONTINUE,
    T_FN,
    T_RETURN, T_NULL,
    T_AND, T_OR,
    T_ADD_SET, T_SUB_SET, T_MUL_SET, T_DIV_SET, T_MOD_SET,
    T_OF,
};

typedef struct Token {
    int kind, line;
    uint64_t integer;
    char *text;
    struct Token *next;
} Token;

static int keyword(const char *name) {
    if (!strcmp(name, "print")) return T_PRINT;
    if (!strcmp(name, "let")) return T_LET;
    if (!strcmp(name, "true")) return T_TRUE;
    if (!strcmp(name, "false")) return T_FALSE;
    if (!strcmp(name, "if")) return T_IF;
    if (!strcmp(name, "else")) return T_ELSE;
    if (!strcmp(name, "while")) return T_WHILE;
    if (!strcmp(name, "for")) return T_FOR;
    if (!strcmp(name, "break")) return T_BREAK;
    if (!strcmp(name, "continue")) return T_CONTINUE;
    if (!strcmp(name, "fn")) return T_FN;
    if (!strcmp(name, "return")) return T_RETURN;
    if (!strcmp(name, "null")) return T_NULL;
    if (!strcmp(name, "of")) return T_OF;
    return T_NAME;
}

static Token *lex(const char *source) {
    Token head = {0}, *tail = &head;
    const char *p = source;
    int line = 1;
    while (*p) {
        if (isspace((unsigned char)*p)) {
            if (*p == '\n') ++line;
            ++p;
            continue;
        }
        if (p[0] == '/' && p[1] == '/') {
            while (*p && *p != '\n') ++p;
            continue;
        }
        if (p[0] == '/' && p[1] == '*') {
            int start = line;
            p += 2;
            while (*p && !(p[0] == '*' && p[1] == '/')) {
                if (*p == '\n') ++line;
                ++p;
            }
            if (!*p) fail(start, "unterminated comment");
            p += 2;
            continue;
        }
        Token *token = allocate(sizeof(*token));
        token->line = line;
        tail->next = token;
        tail = token;
        if (isdigit((unsigned char)*p)) {
            token->kind = T_INT;
            const uint64_t limit = (uint64_t)INT64_MAX + 1;
            do {
                unsigned digit = (unsigned)(*p++ - '0');
                if (token->integer > (limit - digit) / 10)
                    fail(line, "integer overflow");
                token->integer = token->integer * 10 + digit;
            } while (isdigit((unsigned char)*p));
            continue;
        }
        if (isalpha((unsigned char)*p) || *p == '_') {
            const char *start = p++;
            while (isalnum((unsigned char)*p) || *p == '_') ++p;
            token->text = copy_text(start, (size_t)(p - start));
            token->kind = keyword(token->text);
            continue;
        }
        if (*p == '"') {
            ++p;
            const char *end = p;
            while (*end) {
                if (*end == '"') break;
                if (*end == '\\' && end[1]) ++end;
                ++end;
            }
            if (!*end) fail(token->line, "unterminated string");
            char *out = allocate((size_t)(end - p) + 1);
            token->text = out;
            token->kind = T_STRING;
            while (p < end) {
                if (*p == '\n') ++line;
                if (*p == '\\') {
                    ++p;
                    switch (*p) {
                        case 'n': *out++ = '\n'; break;
                        case 't': *out++ = '\t'; break;
                        case '\\': *out++ = '\\'; break;
                        case '"': *out++ = '"'; break;
                        default:
                            *out++ = '\\';
                            *out++ = *p;
                            if (*p == '\n') ++line;
                            break;
                    }
                    ++p;
                } else {
                    *out++ = *p++;
                }
            }
            p = end + 1;
            continue;
        }
        if (p[1] == '=') {
            int kind = 0;
            switch (*p) {
                case '=': kind = T_EQ; break;
                case '!': kind = T_NE; break;
                case '<': kind = T_LE; break;
                case '>': kind = T_GE; break;
                case '+': kind = T_ADD_SET; break;
                case '-': kind = T_SUB_SET; break;
                case '*': kind = T_MUL_SET; break;
                case '/': kind = T_DIV_SET; break;
                case '%': kind = T_MOD_SET; break;
            }
            if (kind) {
                token->kind = kind;
                p += 2;
                continue;
            }
        }
        if ((p[0] == '&' && p[1] == '&') || (p[0] == '|' && p[1] == '|')) {
            token->kind = *p == '&' ? T_AND : T_OR;
            p += 2;
            continue;
        }
        if (strchr(";=+-*/%(){}[],:.!<>", *p)) {
            token->kind = (unsigned char)*p++;
            continue;
        }
        fail(line, "unexpected character");
    }
    tail->next = allocate(sizeof(Token));
    tail->next->kind = T_EOF;
    tail->next->line = line;
    return head.next;
}

enum NodeKind {
    N_INT, N_NAME, N_PRINT, N_EXPR,
    N_LET,
    N_STRING,
    N_BOOL,
    N_BINARY, N_UNARY,
    N_BLOCK, N_IF,
    N_WHILE,
    N_ASSIGN,
    N_FOR,
    N_BREAK,
    N_CONTINUE,
    N_ARRAY, N_INDEX,
    N_CALL,
    N_MAP,
    N_FUNCTION, N_DECLARE_FUNCTION,
    N_RETURN, N_NULL,
    N_FOR_OF,
    N_METHOD,
};

typedef struct Node {
    int kind, line, op;
    int64_t integer;
    char *text;
    struct Node *a, *b, *c, *d, *list, *next;
} Node;

typedef struct Parser {
    Token *token;
    int loops;
    int functions;
} Parser;

static Node *node(int kind, int line) {
    Node *result = allocate(sizeof(*result));
    result->kind = kind;
    result->line = line;
    return result;
}

static int take(Parser *parser, int kind) {
    if (parser->token->kind != kind) return 0;
    parser->token = parser->token->next;
    return 1;
}

static Token *expect(Parser *parser, int kind, const char *message) {
    Token *token = parser->token;
    if (!take(parser, kind)) fail(token->line, message);
    return token;
}

static Node *expression(Parser *parser);
static Node *statement(Parser *parser);

static Node *block(Parser *parser, int line) {
    Node *result = node(N_BLOCK, line), **tail = &result->list;
    while (parser->token->kind != '}') {
        if (parser->token->kind == T_EOF) fail(parser->token->line, "expected '}'");
        *tail = statement(parser);
        tail = &(*tail)->next;
    }
    expect(parser, '}', "expected '}'");
    return result;
}

static Node *function_body(Parser *parser, int line) {
    Node *result = node(N_FUNCTION, line), **tail = &result->list;
    expect(parser, '(', "expected '(' after function name");
    if (parser->token->kind != ')') {
        do {
            Token *parameter = expect(parser, T_NAME, "expected parameter name");
            for (Node *p = result->list; p; p = p->next)
                if (!strcmp(p->text, parameter->text)) fail(parameter->line, "duplicate parameter");
            *tail = node(N_NAME, parameter->line);
            (*tail)->text = parameter->text;
            tail = &(*tail)->next;
        } while (take(parser, ','));
    }
    expect(parser, ')', "expected ')' after parameters");
    expect(parser, '{', "expected function body");
    int previous_loops = parser->loops;
    parser->loops = 0;
    ++parser->functions;
    result->a = block(parser, line);
    --parser->functions;
    parser->loops = previous_loops;
    return result;
}

static Node *primary(Parser *parser) {
    Token *token = parser->token;
    Node *result;
    if (take(parser, T_INT)) {
        if (token->integer > INT64_MAX) fail(token->line, "integer overflow");
        result = node(N_INT, token->line);
        result->integer = (int64_t)token->integer;
        return result;
    }
    if (take(parser, T_NAME)) {
        result = node(N_NAME, token->line);
        result->text = token->text;
        return result;
    }
    if (take(parser, T_STRING)) {
        result = node(N_STRING, token->line);
        result->text = token->text;
        return result;
    }
    if (take(parser, T_TRUE) || take(parser, T_FALSE)) {
        result = node(N_BOOL, token->line);
        result->integer = token->kind == T_TRUE;
        return result;
    }
    if (take(parser, '(')) {
        result = expression(parser);
        expect(parser, ')', "expected ')'");
        return result;
    }
    if (take(parser, '[')) {
        result = node(N_ARRAY, token->line);
        Node **tail = &result->list;
        if (parser->token->kind != ']') {
            do {
                *tail = expression(parser);
                tail = &(*tail)->next;
            } while (take(parser, ','));
        }
        expect(parser, ']', "expected ']'");
        return result;
    }
    if (take(parser, '{')) {
        result = node(N_MAP, token->line);
        Node **tail = &result->list;
        if (parser->token->kind != '}') {
            do {
                *tail = expression(parser);
                expect(parser, ':', "expected ':' after map key");
                Node *value = expression(parser);
                (*tail)->next = value;
                tail = &value->next;
            } while (take(parser, ','));
        }
        expect(parser, '}', "expected '}' after map entries");
        return result;
    }
    if (take(parser, T_NULL)) return node(N_NULL, token->line);
    if (take(parser, T_FN)) return function_body(parser, token->line);
    fail(token->line, "expected expression");
    return NULL;
}

static Node *postfix(Parser *parser) {
    Node *result = primary(parser);
    for (;;) {
        if (take(parser, '[')) {
            Node *index = node(N_INDEX, result->line);
            index->a = result;
            index->b = expression(parser);
            expect(parser, ']', "expected ']' after index");
            result = index;
            continue;
        }
        if (take(parser, '(')) {
            Node *call = node(N_CALL, result->line);
            call->a = result;
            Node **tail = &call->list;
            if (parser->token->kind != ')') {
                do {
                    *tail = expression(parser);
                    tail = &(*tail)->next;
                } while (take(parser, ','));
            }
            expect(parser, ')', "expected ')' after arguments");
            result = call;
            continue;
        }
        if (take(parser, '.')) {
            Token *name = expect(parser, T_NAME, "expected method name");
            Node *method = node(N_METHOD, name->line);
            method->text = name->text;
            method->a = result;
            expect(parser, '(', "expected '(' after method name");
            Node **tail = &method->list;
            if (parser->token->kind != ')') {
                do {
                    *tail = expression(parser);
                    tail = &(*tail)->next;
                } while (take(parser, ','));
            }
            expect(parser, ')', "expected ')' after method arguments");
            result = method;
            continue;
        }
        break;
    }
    return result;
}

static Node *unary(Parser *parser) {
    Token *token = parser->token;
    if (take(parser, '-')
        || take(parser, '!')
    ) {
        if (token->kind == '-' && parser->token->kind == T_INT &&
            parser->token->integer == (uint64_t)INT64_MAX + 1) {
            parser->token = parser->token->next;
            Node *result = node(N_INT, token->line);
            result->integer = INT64_MIN;
            return result;
        }
        Node *result = node(N_UNARY, token->line);
        result->op = token->kind;
        result->a = unary(parser);
        return result;
    }
    return postfix(parser);
}

static int precedence(int op) {
    switch (op) {
        case '*': case '/': case '%': return 6;
        case '+': case '-': return 5;
        case '<': case '>': case T_LE: case T_GE: return 4;
        case T_EQ: case T_NE: return 3;
        case T_AND: return 2;
        case T_OR: return 1;
        default: return 0;
    }
}

static Node *binary(Parser *parser, int minimum) {
    Node *left = unary(parser);
    for (;;) {
        Token *token = parser->token;
        int level = precedence(token->kind);
        if (level < minimum) break;
        parser->token = token->next;
        Node *result = node(N_BINARY, token->line);
        result->op = token->kind;
        result->a = left;
        result->b = binary(parser, level + 1);
        left = result;
    }
    return left;
}

static int assignment_operator(int kind) {
    if (kind == '=') return 1;
    return kind == T_ADD_SET || kind == T_SUB_SET || kind == T_MUL_SET ||
           kind == T_DIV_SET || kind == T_MOD_SET;
}

static int assignable(Node *value) {
    if (value->kind == N_INDEX) return assignable(value->a);
    return value->kind == N_NAME;
}

static Node *expression(Parser *parser) {
    Node *result = binary(parser, 1);
    if (assignment_operator(parser->token->kind)) {
        Token *token = parser->token;
        parser->token = token->next;
        if (!assignable(result)) fail(token->line, "invalid assignment target");
        Node *assignment = node(N_ASSIGN, token->line);
        assignment->op = token->kind;
        assignment->a = result;
        assignment->b = expression(parser);
        result = assignment;
    }
    return result;
}

/* Names of a destructuring pattern; the opening '[' is already consumed. */
static Node *binding_names(Parser *parser) {
    Node *first = NULL, **tail = &first;
    do {
        Token *name = expect(parser, T_NAME, "expected binding name");
        *tail = node(N_NAME, name->line);
        (*tail)->text = name->text;
        tail = &(*tail)->next;
    } while (take(parser, ','));
    expect(parser, ']', "expected ']' after binding names");
    return first;
}

/* True at '[' name {',' name} ']' 'of': the head of a destructuring for-of loop. */
static int pattern_loop(Token *token) {
    token = token->next;
    while (token->kind == T_NAME) {
        token = token->next;
        if (token->kind == ']') return token->next->kind == T_OF;
        if (token->kind != ',') return 0;
        token = token->next;
    }
    return 0;
}

static Node *declaration(Parser *parser, int line) {
    Node *result = node(N_LET, line);
    if (take(parser, '[')) result->list = binding_names(parser);
    else result->text = expect(parser, T_NAME, "expected binding name")->text;
    expect(parser, '=', "expected '=' in declaration");
    result->a = expression(parser);
    return result;
}

static Node *statement(Parser *parser) {
    Token *token = parser->token;
    Node *result;
    if (take(parser, T_PRINT)) {
        result = node(N_PRINT, token->line);
        result->a = expression(parser);
        expect(parser, ';', "expected ';' after print");
        return result;
    }
    if (take(parser, T_LET)) {
        result = declaration(parser, token->line);
        expect(parser, ';', "expected ';' after declaration");
        return result;
    }
    if (take(parser, '{')) return block(parser, token->line);
    if (take(parser, T_IF)) {
        result = node(N_IF, token->line);
        expect(parser, '(', "expected '(' after if");
        result->a = expression(parser);
        expect(parser, ')', "expected ')' after condition");
        result->b = statement(parser);
        if (take(parser, T_ELSE)) result->c = statement(parser);
        return result;
    }
    if (take(parser, T_WHILE)) {
        result = node(N_WHILE, token->line);
        expect(parser, '(', "expected '(' after while");
        result->a = expression(parser);
        expect(parser, ')', "expected ')' after condition");
        ++parser->loops;
        result->b = statement(parser);
        --parser->loops;
        return result;
    }
    if (take(parser, T_FOR)) {
        expect(parser, '(', "expected '(' after for");
        int pattern = parser->token->kind == '[' && pattern_loop(parser->token);
        if (pattern || (parser->token->kind == T_NAME && parser->token->next->kind == T_OF)) {
            result = node(N_FOR_OF, token->line);
            if (pattern) {
                parser->token = parser->token->next;
                result->list = binding_names(parser);
                parser->token = parser->token->next;
            } else {
                result->text = parser->token->text;
                parser->token = parser->token->next->next;
            }
            result->a = expression(parser);
            expect(parser, ')', "expected ')' after iterable");
            ++parser->loops;
            result->b = statement(parser);
            --parser->loops;
            return result;
        }
        result = node(N_FOR, token->line);
        if (!take(parser, ';')) {
            if (take(parser, T_LET)) result->a = declaration(parser, token->line);
            else {
                result->a = node(N_EXPR, parser->token->line);
                result->a->a = expression(parser);
            }
            expect(parser, ';', "expected ';' after for initializer");
        }
        if (!take(parser, ';')) {
            result->b = expression(parser);
            expect(parser, ';', "expected ';' after for condition");
        }
        if (!take(parser, ')')) {
            result->c = expression(parser);
            expect(parser, ')', "expected ')' after for step");
        }
        ++parser->loops;
        result->d = statement(parser);
        --parser->loops;
        return result;
    }
    if (take(parser, T_BREAK)) {
        if (!parser->loops) fail(token->line, "break outside loop");
        expect(parser, ';', "expected ';' after break");
        return node(N_BREAK, token->line);
    }
    if (take(parser, T_CONTINUE)) {
        if (!parser->loops) fail(token->line, "continue outside loop");
        expect(parser, ';', "expected ';' after continue");
        return node(N_CONTINUE, token->line);
    }
    if (take(parser, T_FN)) {
        result = node(N_DECLARE_FUNCTION, token->line);
        result->text = expect(parser, T_NAME, "expected function name")->text;
        result->a = function_body(parser, token->line);
        return result;
    }
    if (take(parser, T_RETURN)) {
        if (!parser->functions) fail(token->line, "return outside function");
        result = node(N_RETURN, token->line);
        if (parser->token->kind != ';') result->a = expression(parser);
        expect(parser, ';', "expected ';' after return");
        return result;
    }
    result = node(N_EXPR, token->line);
    if (!take(parser, ';')) {
        result->a = expression(parser);
        expect(parser, ';', "expected ';' after expression");
    }
    return result;
}

/* Runtime values are tagged: booleans never silently become integers. */
typedef struct Environment Environment;
typedef struct Array Array;
typedef struct Map Map;
typedef struct Function Function;

enum ValueKind {
    V_INT,
    V_STRING,
    V_BOOL,
    V_ARRAY,
    V_BUILTIN,
    V_MAP,
    V_FUNCTION,
    V_NULL,
};
typedef struct Value {
    int kind;
    union {
        int64_t integer;
        char *string;
        Array *array;
        int builtin;
        Map *map;
        Function *function;
    } as;
} Value;

static Value integer(int64_t number) {
    Value result = {.kind = V_INT};
    result.as.integer = number;
    return result;
}

static Value string(char *text) {
    Value result = {.kind = V_STRING};
    result.as.string = text;
    return result;
}
static Value boolean(int truth) {
    Value result = {.kind = V_BOOL};
    result.as.integer = !!truth;
    return result;
}
static Value null_value(void) {
    Value result = {.kind = V_NULL};
    return result;
}

struct Array {
    size_t length, capacity;
    Value *values;
};
static Value array_value(void) {
    Value result = {.kind = V_ARRAY};
    result.as.array = allocate(sizeof(Array));
    return result;
}

static void append(Array *array, Value value) {
    if (array->length == array->capacity) {
        size_t capacity = array->capacity ? array->capacity * 2 : 4;
        if (capacity < array->capacity || capacity > SIZE_MAX / sizeof(Value))
            fail(1, "array size overflow");
        Value *values = allocate(capacity * sizeof(Value));
        if (array->length) memcpy(values, array->values, array->length * sizeof(Value));
        array->values = values;
        array->capacity = capacity;
    }
    array->values[array->length++] = value;
}

typedef struct Entry {
    char *key;
    Value value;
} Entry;
struct Map {
    size_t length, capacity;
    Entry *entries;
};

static Value map_value(void) {
    Value result = {.kind = V_MAP};
    result.as.map = allocate(sizeof(Map));
    return result;
}

static size_t map_find(Map *map, const char *key) {
    for (size_t i = 0; i < map->length; ++i)
        if (!strcmp(map->entries[i].key, key)) return i;
    return map->length;
}

/* Duplicate literal keys replace in place, retaining first insertion order. */
static void map_set(Map *map, char *key, Value value) {
    size_t index = map_find(map, key);
    if (index < map->length) {
        map->entries[index].value = value;
        return;
    }
    if (map->length == map->capacity) {
        size_t capacity = map->capacity ? map->capacity * 2 : 4;
        if (capacity < map->capacity || capacity > SIZE_MAX / sizeof(Entry))
            fail(1, "map size overflow");
        Entry *entries = allocate(capacity * sizeof(Entry));
        if (map->length) memcpy(entries, map->entries, map->length * sizeof(Entry));
        map->entries = entries;
        map->capacity = capacity;
    }
    map->entries[map->length++] = (Entry){key, value};
}

typedef struct Binding {
    char *name;
    Value value;
    struct Binding *next;
} Binding;
struct Environment {
    Environment *parent;
    Binding *bindings;
};

static Environment *environment(Environment *parent) {
    Environment *result = allocate(sizeof(*result));
    result->parent = parent;
    return result;
}
static Binding *find_binding(Environment *env, const char *name) {
    for (; env; env = env->parent)
        for (Binding *binding = env->bindings; binding; binding = binding->next)
            if (!strcmp(binding->name, name)) return binding;
    return NULL;
}

static void bind(Environment *env, char *name, Value value, int line) {
    for (Binding *binding = env->bindings; binding; binding = binding->next)
        if (!strcmp(binding->name, name)) fail(line, "duplicate binding");
    Binding *binding = allocate(sizeof(*binding));
    binding->name = name;
    binding->value = value;
    binding->next = env->bindings;
    env->bindings = binding;
}

/* Bind each name of a pattern to the matching element of an array of exactly that length. */
static void destructure(Node *names, Value value, Environment *env, int line) {
    if (value.kind != V_ARRAY) fail(line, "type error: destructuring requires an array");
    size_t count = 0, index = 0;
    for (Node *name = names; name; name = name->next) ++count;
    if (value.as.array->length != count) fail(line, "destructuring length mismatch");
    for (Node *name = names; name; name = name->next)
        bind(env, name->text, value.as.array->values[index++], name->line);
}

struct Function {
    Node *syntax;
    Environment *captured;
};
static int call_depth;

static Value function_value(Node *syntax, Environment *env) {
    Value result = {.kind = V_FUNCTION};
    result.as.function = allocate(sizeof(Function));
    result.as.function->syntax = syntax;
    result.as.function->captured = env;
    return result;
}

static int truthy(Value value, int line) {
    if (value.kind == V_INT || value.kind == V_BOOL) return value.as.integer != 0;
    fail(line, "type error: condition requires boolean or integer");
    return 0;
}

static int equal(Value a, Value b) {
    if (a.kind != b.kind) return 0;
    switch (a.kind) {
        case V_INT: case V_BOOL: return a.as.integer == b.as.integer;
        case V_STRING: return !strcmp(a.as.string, b.as.string);
        case V_ARRAY: return a.as.array == b.as.array;
        case V_BUILTIN: return a.as.builtin == b.as.builtin;
        case V_MAP: return a.as.map == b.as.map;
        case V_FUNCTION: return a.as.function == b.as.function;
        case V_NULL: return 1;
    }
    return 0;
}

static Value operate(int op, Value a, Value b, int line) {
    if (op == T_EQ) return boolean(equal(a, b));
    if (op == T_NE) return boolean(!equal(a, b));
    if (op == '+' && a.kind == V_STRING && b.kind == V_STRING) {
        size_t left = strlen(a.as.string), right = strlen(b.as.string);
        if (right > SIZE_MAX - left - 1) fail(line, "string size overflow");
        char *text = allocate(left + right + 1);
        memcpy(text, a.as.string, left);
        memcpy(text + left, b.as.string, right);
        return string(text);
    }
    if (a.kind != V_INT || b.kind != V_INT) fail(line, "type error: expected integers");
    int64_t x = a.as.integer, y = b.as.integer, result;
    switch (op) {
        case '+':
            if (__builtin_add_overflow(x, y, &result)) fail(line, "integer overflow");
            return integer(result);
        case '-':
            if (__builtin_sub_overflow(x, y, &result)) fail(line, "integer overflow");
            return integer(result);
        case '*':
            if (__builtin_mul_overflow(x, y, &result)) fail(line, "integer overflow");
            return integer(result);
        case '/': case '%':
            if (!y) fail(line, "division by zero");
            if (x == INT64_MIN && y == -1) fail(line, "integer overflow");
            return integer(op == '/' ? x / y : x % y);
        case '<': return boolean(x < y);
        case '>': return boolean(x > y);
        case T_LE: return boolean(x <= y);
        case T_GE: return boolean(x >= y);
    }
    fail(line, "invalid operator");
    return integer(0);
}

/* Formatting is structural and does not mutate values. Cyclic aggregate graphs
 * are rejected explicitly instead of overflowing the native call stack. */
static void print_value(Value value, const void **ancestors, size_t depth, int line) {
    switch (value.kind) {
        case V_INT: printf("%" PRId64, value.as.integer); return;
        case V_STRING: fputs(value.as.string, stdout); return;
        case V_BOOL: fputs(value.as.integer ? "true" : "false", stdout); return;
        case V_NULL: fputs("null", stdout); return;
        case V_ARRAY: {
            Array *array = value.as.array;
            if (depth == 256) fail(line, "value nesting limit exceeded");
            for (size_t i = 0; i < depth; ++i)
                if (ancestors[i] == array) fail(line, "cyclic value cannot be printed");
            ancestors[depth] = array;
            putchar('[');
            for (size_t i = 0; i < array->length; ++i) {
                if (i) fputs(", ", stdout);
                print_value(array->values[i], ancestors, depth + 1, line);
            }
            putchar(']');
            return;
        }
        case V_MAP: {
            Map *map = value.as.map;
            if (depth == 256) fail(line, "value nesting limit exceeded");
            for (size_t i = 0; i < depth; ++i)
                if (ancestors[i] == map) fail(line, "cyclic value cannot be printed");
            ancestors[depth] = map;
            putchar('{');
            for (size_t i = 0; i < map->length; ++i) {
                if (i) fputs(", ", stdout);
                fputs(map->entries[i].key, stdout);
                fputs(": ", stdout);
                print_value(map->entries[i].value, ancestors, depth + 1, line);
            }
            putchar('}');
            return;
        }
        default: fail(line, "type error: value cannot be printed");
    }
}

typedef struct Flow {
    int signal; /* 0 normal, 1 return, 2 break, 3 continue */
    Value value;
} Flow;
static Value evaluate(Node *syntax, Environment *env);
static Flow execute(Node *syntax, Environment *env);

static Flow execute_list(Node *first, Environment *env) {
    for (Node *syntax = first; syntax; syntax = syntax->next) {
        Flow result = execute(syntax, env);
        if (result.signal) return result;
    }
    Flow normal = {0};
    return normal;
}

static size_t array_index(Array *array, Value index, int line) {
    if (index.kind != V_INT) fail(line, "type error: array index must be an integer");
    if (index.as.integer < 0 || (uint64_t)index.as.integer >= array->length)
        fail(line, "index out of bounds");
    return (size_t)index.as.integer;
}

static Value indexed(Value container, Value index, int line) {
    if (container.kind == V_ARRAY)
        return container.as.array->values[array_index(container.as.array, index, line)];
    if (container.kind == V_MAP) {
        if (index.kind != V_STRING) fail(line, "type error: map key must be a string");
        size_t position = map_find(container.as.map, index.as.string);
        if (position == container.as.map->length) fail(line, "missing map key");
        return container.as.map->entries[position].value;
    }
    fail(line, "type error: value is not indexable");
    return integer(0);
}

/* Resolve the lvalue before evaluating the RHS. Retain aggregate identity and
 * numeric index, never a pointer invalidated when an RHS push grows storage. */
typedef struct Target {
    Binding *binding;
    Value container, index;
} Target;

static Target target(Node *syntax, Environment *env) {
    Target result = {0};
    if (syntax->kind == N_NAME) {
        result.binding = find_binding(env, syntax->text);
        if (!result.binding) fail(syntax->line, "unknown name in assignment");
        return result;
    }
    if (syntax->kind == N_INDEX) {
        result.container = evaluate(syntax->a, env);
        result.index = evaluate(syntax->b, env);
        if (result.container.kind == V_ARRAY) {
            (void)array_index(result.container.as.array, result.index, syntax->line);
            return result;
        }
        if (result.container.kind == V_MAP) {
            if (result.index.kind != V_STRING) fail(syntax->line, "type error: map key must be a string");
            return result;
        }
        fail(syntax->line, "type error: invalid indexed assignment");
    }
    fail(syntax->line, "invalid assignment target");
    return result;
}

static Value target_read(Target target, int line) {
    if (target.binding) return target.binding->value;
    return indexed(target.container, target.index, line);
}

static void target_write(Target target, Value value, int line) {
    if (target.binding) {
        target.binding->value = value;
        return;
    }
    if (target.container.kind == V_ARRAY) {
        size_t position = array_index(target.container.as.array, target.index, line);
        target.container.as.array->values[position] = value;
        return;
    }
    if (target.container.kind == V_MAP) {
        map_set(target.container.as.map, target.index.as.string, value);
        return;
    }
    fail(line, "invalid assignment target");
}

enum Builtin {
    B_LEN,
    B_PUSH,
    B_HAS, B_DELETE,
    B_KEYS,
};

static void arity(size_t actual, size_t expected, int line) {
    if (actual != expected) fail(line, "wrong arity");
}

static Value builtin(int id, Value *args, size_t count, int line) {
    switch (id) {
        case B_LEN:
            arity(count, 1, line);
            if (args[0].kind == V_ARRAY) return integer((int64_t)args[0].as.array->length);
            if (args[0].kind == V_STRING) return integer((int64_t)strlen(args[0].as.string));
            fail(line, "type error: len requires array or string");
            break;
        case B_PUSH:
            arity(count, 2, line);
            if (args[0].kind != V_ARRAY) fail(line, "type error: push requires an array");
            append(args[0].as.array, args[1]);
            return integer((int64_t)args[0].as.array->length);
        case B_HAS: case B_DELETE: {
            arity(count, 2, line);
            if (args[0].kind != V_MAP || args[1].kind != V_STRING)
                fail(line, "type error: expected map and string key");
            Map *map = args[0].as.map;
            size_t index = map_find(map, args[1].as.string);
            int found = index < map->length;
            if (id == B_DELETE && found) {
                memmove(map->entries + index, map->entries + index + 1,
                        (map->length - index - 1) * sizeof(Entry));
                --map->length;
            }
            return boolean(found);
        }
        case B_KEYS: {
            arity(count, 1, line);
            if (args[0].kind != V_MAP) fail(line, "type error: keys requires a map");
            Value result = array_value();
            Map *map = args[0].as.map;
            for (size_t i = 0; i < map->length; ++i)
                append(result.as.array, string(map->entries[i].key));
            return result;
        }
    }
    fail(line, "unknown builtin");
    return integer(0);
}

static void install_builtin(Environment *env, char *name, int id) {
    Value value = {.kind = V_BUILTIN};
    value.as.builtin = id;
    bind(env, name, value, 1);
}

static Value *arguments(Node *first, Environment *env, size_t *count) {
    *count = 0;
    for (Node *arg = first; arg; arg = arg->next) ++*count;
    if (*count > SIZE_MAX / sizeof(Value)) fail(first->line, "argument count overflow");
    Value *values = *count ? allocate(*count * sizeof(Value)) : NULL;
    size_t index = 0;
    for (Node *arg = first; arg; arg = arg->next)
        values[index++] = evaluate(arg, env);
    return values;
}

static Value call(Value callee, Value *args, size_t count, int line) {
    if (callee.kind == V_BUILTIN) return builtin(callee.as.builtin, args, count, line);
    if (callee.kind == V_FUNCTION) {
        Function *function = callee.as.function;
        size_t parameters = 0;
        for (Node *p = function->syntax->list; p; p = p->next) ++parameters;
        arity(count, parameters, line);
        if (call_depth >= 256) fail(line, "call frame limit exceeded");
        ++call_depth;
        Environment *local = environment(function->captured);
        size_t index = 0;
        for (Node *p = function->syntax->list; p; p = p->next)
            bind(local, p->text, args[index++], line);
        Flow result = execute(function->syntax->a, local);
        --call_depth;
        return result.signal == 1 ? result.value : null_value();
    }
    fail(line, "not callable");
    return integer(0);
}

static size_t clamp_bound(Value bound, size_t length, int line) {
    if (bound.kind != V_INT) fail(line, "type error: slice bounds must be integers");
    if (bound.as.integer <= 0) return 0;
    if ((uint64_t)bound.as.integer > length) return length;
    return (size_t)bound.as.integer;
}

static Value method(Value receiver, const char *name, Value *args, size_t count, int line) {
    if (!strcmp(name, "slice")) {
        arity(count, 2, line);
        if (receiver.kind == V_STRING) {
            size_t length = strlen(receiver.as.string);
            size_t start = clamp_bound(args[0], length, line);
            size_t end = clamp_bound(args[1], length, line);
            if (end < start) end = start;
            return string(copy_text(receiver.as.string + start, end - start));
        }
        if (receiver.kind == V_ARRAY) {
            Array *array = receiver.as.array;
            size_t start = clamp_bound(args[0], array->length, line);
            size_t end = clamp_bound(args[1], array->length, line);
            Value result = array_value();
            for (size_t i = start; i < end; ++i) append(result.as.array, array->values[i]);
            return result;
        }
        fail(line, "type error: slice receiver is unsupported");
    }
    if (!strcmp(name, "indexOf")) {
        arity(count, 1, line);
        if (receiver.kind != V_STRING || args[0].kind != V_STRING)
            fail(line, "type error: indexOf requires strings");
        const char *match = strstr(receiver.as.string, args[0].as.string);
        return integer(match ? (int64_t)(match - receiver.as.string) : -1);
    }
    if (!strcmp(name, "concat")) {
        arity(count, 1, line);
        if (receiver.kind != V_ARRAY || args[0].kind != V_ARRAY)
            fail(line, "type error: concat requires arrays");
        Value result = array_value();
        for (size_t i = 0; i < receiver.as.array->length; ++i)
            append(result.as.array, receiver.as.array->values[i]);
        for (size_t i = 0; i < args[0].as.array->length; ++i)
            append(result.as.array, args[0].as.array->values[i]);
        return result;
    }
    if (!strcmp(name, "get")) {
        arity(count, 2, line);
        if (receiver.kind != V_MAP || args[0].kind != V_STRING)
            fail(line, "type error: get requires map and string key");
        Map *map = receiver.as.map;
        size_t index = map_find(map, args[0].as.string);
        return index == map->length ? args[1] : map->entries[index].value;
    }
    fail(line, "unknown method");
    return integer(0);
}

static Value evaluate(Node *syntax, Environment *env) {
    switch (syntax->kind) {
        case N_INT: return integer(syntax->integer);
        case N_NAME: {
            Binding *binding = find_binding(env, syntax->text);
            if (binding) return binding->value;
            fail(syntax->line, "unknown name");
            break;
        }
        case N_STRING: return string(syntax->text);
        case N_BOOL: return boolean((int)syntax->integer);
        case N_NULL: return null_value();
        case N_UNARY: {
            Value value = evaluate(syntax->a, env);
            if (syntax->op == '!') return boolean(!truthy(value, syntax->line));
            if (value.kind != V_INT) fail(syntax->line, "type error: negation requires integer");
            if (value.as.integer == INT64_MIN) fail(syntax->line, "integer overflow");
            return integer(-value.as.integer);
        }
        case N_BINARY: {
            Value a = evaluate(syntax->a, env);
            if (syntax->op == T_AND) {
                if (!truthy(a, syntax->line)) return a;
                return evaluate(syntax->b, env);
            }
            if (syntax->op == T_OR) {
                if (truthy(a, syntax->line)) return a;
                return evaluate(syntax->b, env);
            }
            Value b = evaluate(syntax->b, env);
            return operate(syntax->op, a, b, syntax->line);
        }
        case N_ASSIGN: {
            Target destination = target(syntax->a, env);
            Value previous = integer(0);
            if (syntax->op != '=') previous = target_read(destination, syntax->line);
            Value value = evaluate(syntax->b, env);
            if (syntax->op != '=') {
                int op = 0;
                switch (syntax->op) {
                    case T_ADD_SET: op = '+'; break;
                    case T_SUB_SET: op = '-'; break;
                    case T_MUL_SET: op = '*'; break;
                    case T_DIV_SET: op = '/'; break;
                    case T_MOD_SET: op = '%'; break;
                }
                value = operate(op, previous, value, syntax->line);
            }
            target_write(destination, value, syntax->line);
            return value;
        }
        case N_ARRAY: {
            Value result = array_value();
            for (Node *item = syntax->list; item; item = item->next)
                append(result.as.array, evaluate(item, env));
            return result;
        }
        case N_INDEX: {
            Value container = evaluate(syntax->a, env);
            Value index = evaluate(syntax->b, env);
            return indexed(container, index, syntax->line);
        }
        case N_MAP: {
            Value result = map_value();
            for (Node *item = syntax->list; item; item = item->next->next) {
                Value key = evaluate(item, env);
                if (key.kind != V_STRING) fail(item->line, "type error: map key must be a string");
                Value value = evaluate(item->next, env);
                map_set(result.as.map, key.as.string, value);
            }
            return result;
        }
        case N_CALL: {
            Value callee = evaluate(syntax->a, env);
            size_t count;
            Value *args = arguments(syntax->list, env, &count);
            return call(callee, args, count, syntax->line);
        }
        case N_FUNCTION: return function_value(syntax, env);
        case N_METHOD: {
            Value receiver = evaluate(syntax->a, env);
            size_t count;
            Value *args = arguments(syntax->list, env, &count);
            return method(receiver, syntax->text, args, count, syntax->line);
        }
    }
    fail(syntax->line, "invalid expression");
    return integer(0);
}

static Flow execute(Node *syntax, Environment *env) {
    Flow result = {0};
    switch (syntax->kind) {
        case N_PRINT: {
            Value value = evaluate(syntax->a, env);
            const void *ancestors[256];
            print_value(value, ancestors, 0, syntax->line);
            putchar('\n');
            break;
        }
        case N_EXPR:
            if (syntax->a) (void)evaluate(syntax->a, env);
            break;
        case N_LET: {
            Value value = evaluate(syntax->a, env);
            if (syntax->list) destructure(syntax->list, value, env, syntax->line);
            else bind(env, syntax->text, value, syntax->line);
            break;
        }
        case N_BLOCK:
            return execute_list(syntax->list, environment(env));
        case N_IF:
            if (truthy(evaluate(syntax->a, env), syntax->line)) return execute(syntax->b, env);
            if (syntax->c) return execute(syntax->c, env);
            break;
        case N_WHILE:
            while (truthy(evaluate(syntax->a, env), syntax->line)) {
                Flow body = execute(syntax->b, env);
                if (body.signal == 1) return body;
                if (body.signal == 2) break;
            }
            break;
        case N_FOR: {
            Environment *local = environment(env);
            if (syntax->a) (void)execute(syntax->a, local);
            while (!syntax->b || truthy(evaluate(syntax->b, local), syntax->line)) {
                Flow body = execute(syntax->d, local);
                if (body.signal == 1) return body;
                if (body.signal == 2) break;
                if (syntax->c) (void)evaluate(syntax->c, local);
            }
            break;
        }
        case N_BREAK: result.signal = 2; break;
        case N_CONTINUE: result.signal = 3; break;
        case N_DECLARE_FUNCTION:
            bind(env, syntax->text, function_value(syntax->a, env), syntax->line);
            break;
        case N_RETURN:
            result.signal = 1;
            result.value = syntax->a ? evaluate(syntax->a, env) : null_value();
            break;
        case N_FOR_OF: {
            Value iterable = evaluate(syntax->a, env);
            if (iterable.kind != V_ARRAY) fail(syntax->line, "type error: for-of requires array");
            Array *array = iterable.as.array;
            for (size_t i = 0; i < array->length; ++i) {
                Environment *local = environment(env);
                if (syntax->list) destructure(syntax->list, array->values[i], local, syntax->line);
                else bind(local, syntax->text, array->values[i], syntax->line);
                Flow body = execute(syntax->b, local);
                if (body.signal == 1) return body;
                if (body.signal == 2) break;
            }
            break;
        }
        default: fail(syntax->line, "invalid statement");
    }
    return result;
}

static char *read_source(const char *path) {
    FILE *file = fopen(path, "rb");
    if (!file) fail(1, "cannot read source file");
    if (fseek(file, 0, SEEK_END) || ftell(file) < 0) {
        fclose(file);
        fail(1, "cannot measure source file");
    }
    long size = ftell(file);
    if (fseek(file, 0, SEEK_SET)) {
        fclose(file);
        fail(1, "cannot read source file");
    }
    if ((uintmax_t)size >= SIZE_MAX) fail(1, "source size overflow");
    char *source = allocate((size_t)size + 1);
    size_t count = fread(source, 1, (size_t)size, file);
    int bad = ferror(file);
    fclose(file);
    if (bad || count != (size_t)size) fail(1, "cannot read source file");
    if (memchr(source, '\0', count)) fail(1, "unexpected character: NUL byte");
    return source;
}

int main(int argc, char **argv) {
    if (argc != 2) {
        fputs("usage: minicc FILE\n", stderr);
        return 1;
    }
    char *source = read_source(argv[1]);
    Parser parser = {0};
    parser.token = lex(source);
    Node *program = NULL, **tail = &program;
    while (parser.token->kind != T_EOF) {
        *tail = statement(&parser);
        tail = &(*tail)->next;
    }
    Environment root = {0};
    install_builtin(&root, "len", B_LEN);
    install_builtin(&root, "push", B_PUSH);
    install_builtin(&root, "has", B_HAS);
    install_builtin(&root, "delete", B_DELETE);
    install_builtin(&root, "keys", B_KEYS);
    (void)execute_list(program, &root);
    int status = fflush(stdout) == EOF ? 1 : 0;
    release_arena();
    return status;
}
