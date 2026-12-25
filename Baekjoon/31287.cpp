#include <bits/stdc++.h>
using namespace std;

int n, k;
string s;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    cin >> n >> k;
    cin >> s;

    int curY = 0;
    int curX = 0;

    int limit = min(k, n / 2);
    for (int cycle = 0; cycle < limit; cycle++) {
        for (int i = 0; i < n; i++) {
            if (s[i] == 'U') {
                curY++;
            } else if (s[i] == 'R') {
                curX++;
            } else if (s[i] == 'D') {
                curY--;
            } else if (s[i] == 'L') {
                curX--;
            }
            if (curY == 0 && curX == 0) {
                cout << "YES";
                return 0;
            }
        }
    }

    cout << "NO";
    return 0;
}