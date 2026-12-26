#include <bits/stdc++.h>
using namespace std;

struct Fireball {
    int r;
    int c;
    int weight;
    int speed;
    int dir;
};

vector<Fireball> fireball;
vector<Fireball> board[54][54];

int dy[] = {-1, -1, 0, 1, 1, 1, 0, -1};
int dx[] = {0, 1, 1, 1, 0, -1, -1, -1};

int n, m, k;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    cin >> n >> m >> k;
    for (int i = 0; i < m; i++) {
        int r, c, m, s, d;
        cin >> r >> c >> m >> s >> d;
        fireball.push_back({r, c, m, s, d});
    }

    while (k--) {
        for (int i = 1; i <= n; i++) {
            for (int j = 1; j <= n; j++) {
                board[i][j].clear();
            }
        }
        for (Fireball& f : fireball) {
            int nr = ((f.r - 1 + dy[f.dir] * (f.speed % n) + n) % n) + 1;
            int nc = ((f.c - 1 + dx[f.dir] * (f.speed % n) + n) % n) + 1;

            board[nr][nc].push_back({nr, nc, f.weight, f.speed, f.dir});
        }

        vector<Fireball> temp;
        for (int i = 1; i <= n; i++) {
            for (int j = 1; j <= n; j++) {
                if (board[i][j].size() == 0) continue;
                if (board[i][j].size() == 1) {
                    temp.push_back(board[i][j][0]);
                    continue;
                }

                int wsum = 0, ssum = 0;
                bool allEven = true, allOdd = true;

                for (Fireball& f : board[i][j]) {
                    wsum += f.weight;
                    ssum += f.speed;
                    if (f.dir % 2 == 0)
                        allOdd = false;
                    else
                        allEven = false;
                }

                int nw = wsum / 5;
                if (nw == 0) continue;

                int ns = ssum / board[i][j].size();
                int startdir = (allEven || allOdd) ? 0 : 1;
                for (int d = startdir; d < 8; d += 2) {
                    temp.push_back({i, j, nw, ns, d});
                }
            }
        }
        fireball = temp;
    }

    int ret = 0;
    for (int i = 0; i < fireball.size(); i++) {
        ret += fireball[i].weight;
    }

    cout << ret;

    return 0;
}