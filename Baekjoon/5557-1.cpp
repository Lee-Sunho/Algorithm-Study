#include <bits/stdc++.h>
using namespace std;

int n;
long long dp[104][21];
vector<int> v;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    cin >> n;
    for (int i = 0; i < n; i++) {
        int x;
        cin >> x;
        v.push_back(x);
    }

    int first = v[0];
    int target = v[n - 1];
    dp[0][first] = 1;

    for (int i = 1; i < n; i++) {
        for (int j = 0; j <= 20; j++) {
            if (j - v[i] >= 0) {
                dp[i][j] += dp[i - 1][j - v[i]];
            }
            if (j + v[i] <= 20) {
                dp[i][j] += dp[i - 1][j + v[i]];
            }
        }
    }
    cout << dp[n - 2][target];
}