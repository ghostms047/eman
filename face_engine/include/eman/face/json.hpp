// Minimal read-only JSON, enough for the face config and manifest (offline, no dependency).
#pragma once
#include <map>
#include <string>
#include <vector>

namespace eman::face {

struct Json {
    enum class Type { Null, Bool, Number, String, Array, Object };
    Type type = Type::Null;
    bool boolean = false;
    double number = 0;
    std::string string;
    std::vector<Json> array;
    std::map<std::string, Json> object;

    static Json parse(const std::string& text);       // throws std::runtime_error
    static Json load(const std::string& path);        // throws std::runtime_error
    const Json& operator[](const std::string& key) const;  // Null if absent
    double num(const std::string& key, double fallback) const;
    std::string str(const std::string& key, const std::string& fallback) const;
};

}  // namespace eman::face
