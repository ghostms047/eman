#include "eman/face/json.hpp"

#include <cctype>
#include <cstdlib>
#include <fstream>
#include <sstream>
#include <stdexcept>

namespace eman::face {
namespace {

class Parser {
public:
    explicit Parser(const std::string& text) : s_(text) {}

    Json document() {
        Json v = value(0);
        skip();
        if (i_ != s_.size()) fail("trailing data");
        return v;
    }

private:
    const std::string& s_;
    size_t i_ = 0;

    [[noreturn]] void fail(const char* why) const {
        throw std::runtime_error(std::string("JSON: ") + why + " at byte " + std::to_string(i_));
    }
    void skip() {
        while (i_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[i_]))) ++i_;
    }
    bool eat(char c) {
        skip();
        if (i_ < s_.size() && s_[i_] == c) { ++i_; return true; }
        return false;
    }
    bool word(const char* w) {
        const std::string t(w);
        if (s_.compare(i_, t.size(), t) != 0) return false;
        i_ += t.size();
        return true;
    }
    std::string text() {
        if (!eat('"')) fail("expected string");
        std::string out;
        while (i_ < s_.size() && s_[i_] != '"') {
            char c = s_[i_++];
            if (c == '\\') {
                if (i_ >= s_.size()) break;
                c = s_[i_++];
                if (c == 'n') c = '\n';
                else if (c == 't') c = '\t';
                else if (c != '"' && c != '\\' && c != '/') fail("unsupported escape");
            }
            out += c;
        }
        if (!eat('"')) fail("unterminated string");
        return out;
    }
    Json value(int depth) {
        if (depth > 32) fail("nesting too deep");
        skip();
        if (i_ >= s_.size()) fail("unexpected end");
        Json v;
        if (s_[i_] == '"') {
            v.type = Json::Type::String;
            v.string = text();
        } else if (eat('{')) {
            v.type = Json::Type::Object;
            if (eat('}')) return v;
            do {
                const std::string key = text();
                if (!eat(':')) fail("expected ':'");
                v.object[key] = value(depth + 1);
            } while (eat(','));
            if (!eat('}')) fail("expected '}'");
        } else if (eat('[')) {
            v.type = Json::Type::Array;
            if (eat(']')) return v;
            do v.array.push_back(value(depth + 1));
            while (eat(','));
            if (!eat(']')) fail("expected ']'");
        } else if (word("true")) {
            v.type = Json::Type::Bool;
            v.boolean = true;
        } else if (word("false")) {
            v.type = Json::Type::Bool;
        } else if (!word("null")) {
            const char* start = s_.c_str() + i_;
            char* end = nullptr;
            v.type = Json::Type::Number;
            v.number = std::strtod(start, &end);
            if (end == start) fail("unexpected character");
            i_ += static_cast<size_t>(end - start);
        }
        return v;
    }
};

}  // namespace

Json Json::parse(const std::string& text) { return Parser(text).document(); }

Json Json::load(const std::string& path) {
    std::ifstream in(path, std::ios::binary);
    if (!in) throw std::runtime_error("cannot open " + path);
    std::ostringstream buffer;
    buffer << in.rdbuf();
    return parse(buffer.str());
}

const Json& Json::operator[](const std::string& key) const {
    static const Json none;
    const auto it = object.find(key);
    return it == object.end() ? none : it->second;
}

double Json::num(const std::string& key, double fallback) const {
    const Json& v = (*this)[key];
    return v.type == Type::Number ? v.number : fallback;
}

std::string Json::str(const std::string& key, const std::string& fallback) const {
    const Json& v = (*this)[key];
    return v.type == Type::String ? v.string : fallback;
}

}  // namespace eman::face
