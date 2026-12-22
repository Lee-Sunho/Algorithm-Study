#include <bits/stdc++.h>
using namespace std;

int t;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    cin >> t;
    while (t--) {
        int n, m;
        cin >> n >> m;

        long long dp[31][31];

        for (int i = 1; i <= 30; i++) {
            for (int j = 0; j <= i; j++) {
                if (j == 0 || j == i)
                    dp[i][j] = 1;
                else {
                    dp[i][j] = dp[i - 1][j - 1] + dp[i - 1][j];
                }
            }
        }
        cout << dp[m][n] << '\n';
    }

    return 0;
}
