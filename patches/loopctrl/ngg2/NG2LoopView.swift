// TEST165: the リセマラ screen: one button to start, the result of the last
// session, and the recordings.  All words are Japanese: this build has one
// user.  Everything of the original LoopCtrl is behind the gear.
import SwiftUI
import UIKit

private let gold = Color(red: 0.62, green: 0.46, blue: 0.0)
private let found = Color(red: 0.09, green: 0.48, blue: 0.22)

private struct Panel<Content: View>: View {
    @ViewBuilder var content: Content
    var body: some View {
        VStack(alignment: .leading, spacing: 10) { content }
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(16)
            .background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 18, style: .continuous))
    }
}

private struct NG2LoopValueRow: View {
    let name: String, value: String
    var color: Color = .primary
    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            Text(name)
            Spacer(minLength: 12)
            Text(value).fontWeight(.semibold).foregroundColor(color).multilineTextAlignment(.trailing)
        }
        .accessibilityElement(children: .combine)
    }
}

private struct BigButton: View {
    let title: String, icon: String?
    var detail: String?
    var color: Color = gold
    var height: CGFloat = 54
    let action: () -> Void
    var body: some View {
        Button(action: action) {
            VStack(spacing: 6) {
                HStack(spacing: 10) {
                    if let icon { Image(systemName: icon) }
                    Text(title)
                }
                .font(height > 100 ? .title.bold() : .headline)
                if let detail { Text(detail).font(.subheadline.weight(.medium)) }
            }
            .multilineTextAlignment(.center)
            .foregroundColor(.white)
            .padding(.horizontal, 12).padding(.vertical, 10)
            .frame(maxWidth: .infinity, minHeight: height)
            .background(color, in: RoundedRectangle(cornerRadius: height > 100 ? 26 : 16, style: .continuous))
        }
        .buttonStyle(.plain)
    }
}

/// A stored picture, decoded off the main thread.
private struct StoredPicture: View {
    let url: URL?
    var side: CGFloat = 1200
    @State private var image: UIImage?
    var body: some View {
        Group {
            if let image {
                Image(uiImage: image).resizable().scaledToFit()
            } else {
                Rectangle().fill(Color.black.opacity(0.85)).aspectRatio(896.0 / 414.0, contentMode: .fit)
            }
        }
        .task(id: url) {
            guard let url else { return }
            let size = CGSize(width: side, height: side)
            image = await Task.detached(priority: .utility) {
                UIImage(contentsOfFile: url.path)?.preparingThumbnail(of: Self.fitting(url, size))
            }.value
        }
    }
    private static func fitting(_ url: URL, _ limit: CGSize) -> CGSize {
        guard let size = UIImage(contentsOfFile: url.path)?.size, size.width > 0, size.height > 0 else { return limit }
        let scale = min(1, limit.width / size.width, limit.height / size.height)
        return CGSize(width: size.width * scale, height: size.height * scale)
    }
}

struct NG2LoopHome<Settings: View>: View {
    @ObservedObject var model: NG2LoopModel
    private let settings: () -> Settings
    @Environment(\.scenePhase) private var phase
    @State private var visible = false
    @State private var showSettings = false
    @State private var askSkip = false

    init(model: NG2LoopModel, @ViewBuilder settings: @escaping () -> Settings) {
        self.model = model; self.settings = settings
    }

    var body: some View {
        ScrollView {
            VStack(spacing: 14) {
                if let hit = model.found { foundPart(hit) } else { startPart }
                if let problem = model.problem { problemPart(problem) }
                statusPart
                if model.found == nil, let state = model.state { resultPart(state) }
                recordsPart
            }
            .padding(.horizontal, 16).padding(.bottom, 24)
            .frame(maxWidth: 560)
            .frame(maxWidth: .infinity)
        }
        .background(Color(.systemGroupedBackground).ignoresSafeArea())
        .navigationTitle("リセマラ")
        .toolbar {
            ToolbarItem(placement: .navigationBarTrailing) {
                Button { showSettings = true } label: { Image(systemName: "gearshape") }
                    .accessibilityLabel("サーバーと設定")
            }
        }
        .navigationDestination(isPresented: $showSettings) { settings() }
        .onAppear { visible = true; model.watch(phase == .active); model.reloadRuns() }
        .onDisappear { visible = false; model.watch(false) }
        .onChange(of: phase) { model.watch(visible && $0 == .active) }
        .sheet(isPresented: Binding(get: { model.share != nil }, set: { if !$0 { model.share = nil } })) {
            if let share = model.share {
                NG2LoopShareSheet(files: share.files) { model.finishShare(share, completed: $0) }
            }
        }
    }

    // MARK: Start, or the state of the running loop

    @ViewBuilder private var startPart: some View {
        if model.active || model.starting {
            Panel {
                HStack(spacing: 12) {
                    ProgressView()
                    Text(model.stopping ? "止めています" : (model.starting ? "始めています" : model.state?.note ?? "")).font(.headline)
                }
                if let state = model.state, model.active {
                    NG2LoopValueRow(name: "店を確認", value: "\(state.counts.shops)回")
                    NG2LoopValueRow(name: "読めずにやり直し", value: "\(state.counts.unreadable)回")
                }
                Text("ゲームへ切り替わったら、触らずに待ってください。").font(.subheadline).foregroundColor(.secondary)
            }
            if model.active && !model.stopping {
                BigButton(title: "止める", icon: "stop.fill", color: Color(red: 0.35, green: 0.35, blue: 0.38)) { model.stop() }
            }
        } else {
            BigButton(title: "開始", icon: "play.fill", detail: "のろいのゆびわが出るまで続ける", height: 148) { model.start() }
            Text("ゲームを1-1のポーズ画面にしてから押します。止めるときは、ホームへ戻るかLoopCtrlを開きます。")
                .font(.subheadline).foregroundColor(.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
        }
    }

    // MARK: The find

    @ViewBuilder private func foundPart(_ hit: NG2LoopState.Found) -> some View {
        Text(hit.target ? "のろいのゆびわを発見" : "のろいのゆびわかもしれない商品")
            .font(.title3.bold()).foregroundColor(.white)
            .frame(maxWidth: .infinity, alignment: .leading).padding(16)
            .background(hit.target ? found : Color(red: 0.68, green: 0.33, blue: 0.0),
                        in: RoundedRectangle(cornerRadius: 18, style: .continuous))
            .accessibilityAddTraits(.isHeader)
        if hit.picture != nil {
            StoredPicture(url: model.picture(hit.picture))
                .clipShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
                .accessibilityLabel("見つけた店の画面")
        }
        if let state = model.state {
            Panel {
                NG2LoopValueRow(name: "店を確認", value: "\(state.counts.shops)回")
                NG2LoopValueRow(name: "かかった時間", value: NG2LoopWords.time(state.elapsed))
                NG2LoopValueRow(name: "読めずにやり直し", value: "\(state.counts.unreadable)回")
                if state.counts.undecided > 0 { NG2LoopValueRow(name: "判定できなかった店", value: "\(state.counts.undecided)回") }
            }
        }
        Text(hit.target ? "ゲームは店の前でポーズしています。購入は自分で行ってください。"
             : "ゲームは店の前でポーズしています。商品を自分の目で確かめてください。")
            .font(.subheadline).foregroundColor(.secondary).frame(maxWidth: .infinity, alignment: .leading)
        BigButton(title: "ゲームに戻る", icon: nil) { model.openGame() }
        Button { askSkip = true } label: {
            Text("見送って続ける").font(.headline).frame(maxWidth: .infinity, minHeight: 54)
                .background(Color(.secondarySystemGroupedBackground), in: RoundedRectangle(cornerRadius: 16, style: .continuous))
        }
        .buttonStyle(.plain)
        .alert("この店を見送りますか？", isPresented: $askSkip) {
            Button("見送って続ける", role: .destructive) { model.start(resume: true) }
            Button("やめる", role: .cancel) {}
        } message: { Text("リスタートするので、この店には戻れません。") }
    }

    // MARK: What is in the way, server and space

    @ViewBuilder private func problemPart(_ problem: NG2LoopModel.Problem) -> some View {
        Panel {
            Label(problem.title, systemImage: "exclamationmark.triangle.fill").font(.headline).foregroundColor(.orange)
            Text(problem.detail).font(.subheadline)
            if problem == .setup {
                BigButton(title: "準備の画面を開く", icon: nil) { showSettings = true }
            }
        }
    }
    private var statusPart: some View {
        let space = NG2LoopWords.space(model.freeBytes)
        return Panel {
            NG2LoopValueRow(name: "サーバー", value: model.serverRunning ? "動作中" : "停止中（開始すると動きます）",
                     color: model.serverRunning ? found : .secondary)
            NG2LoopValueRow(name: "空き容量", value: space.text, color: space.enough ? found : .red)
            NG2LoopValueRow(name: "LoopCtrlの使用量", value: NG2LoopWords.used(model.usedBytes), color: .secondary)
        }
    }

    // MARK: The last session

    @ViewBuilder private func resultPart(_ state: NG2LoopState) -> some View {
        if !model.active && !model.starting {
            Panel {
                Text("前回の結果").font(.subheadline).foregroundColor(.secondary)
                if model.interrupted {
                    Text("途中で終わりました").font(.headline)
                    Text("LoopCtrlが終了したためです。「開始」を押すと、残っている記録を取り出してから始めます。").font(.subheadline)
                } else if let end = state.end {
                    Text(end.title).font(.headline)
                    if end.code != "user" { Text(end.detail).font(.subheadline) }
                }
                HStack(alignment: .top) {
                    number("\(state.counts.shops)", "店を確認")
                    number(NG2LoopWords.time(state.elapsed), "時間")
                    number("\(state.counts.unreadable)", "読めずに\nやり直し")
                }
                if state.counts.undecided > 0 {
                    NG2LoopValueRow(name: "判定できなかった店（やり直し）", value: "\(state.counts.undecided)回")
                }
            }
        }
    }
    private func number(_ value: String, _ name: String) -> some View {
        VStack(spacing: 2) {
            Text(value).font(.title2.bold()).minimumScaleFactor(0.6).lineLimit(1)
            Text(name).font(.caption).foregroundColor(.secondary).multilineTextAlignment(.center)
        }
        .frame(maxWidth: .infinity)
        .accessibilityElement(children: .combine)
    }

    // MARK: The recordings

    private var recordsPart: some View {
        Panel {
            NavigationLink { NG2LoopResults(model: model) } label: {
                row("結果の一覧", "\(model.runs.count)回分", "chevron.right")
            }
            Divider()
            Button { model.prepareShare() } label: {
                row(model.preparingShare ? "記録をまとめています" : "記録を送る（調査用）",
                    model.unsent > 0 ? "未送信 \(model.unsent)回分" : "", "square.and.arrow.up")
            }
            .disabled(model.runs.isEmpty || model.preparingShare || model.active || model.starting)
            if !model.shareNote.isEmpty { Text(model.shareNote).font(.subheadline).foregroundColor(.secondary) }
        }
        .buttonStyle(.plain)
    }
    private func row(_ name: String, _ value: String, _ icon: String) -> some View {
        HStack {
            Text(name)
            Spacer(minLength: 12)
            Text(value).font(.subheadline).foregroundColor(.secondary)
            Image(systemName: icon).font(.footnote.weight(.semibold)).foregroundColor(.secondary)
        }
        .frame(minHeight: 32).contentShape(Rectangle())
    }
}

/// 「結果の一覧」: every run, newest first, with its picture.
struct NG2LoopResults: View {
    enum Filter: String, CaseIterable { case all = "すべて", again = "やり直し", hit = "発見" }
    @ObservedObject var model: NG2LoopModel
    @State private var filter = Filter.all
    private static let clock: DateFormatter = {
        let format = DateFormatter(); format.locale = Locale(identifier: "ja_JP"); format.dateFormat = "M/d HH:mm"
        return format
    }()
    private var rows: [NG2LoopRun] {
        model.runs.filter { run in
            switch filter {
            case .all: return true
            case .again: return run.kind == .unreadable || run.kind == .undecided || run.kind == .interrupted
            case .hit: return run.kind == .target || run.kind == .candidate
            }
        }
    }
    var body: some View {
        List {
            Picker("表示", selection: $filter) {
                ForEach(Filter.allCases, id: \.self) { Text($0.rawValue) }
            }
            .pickerStyle(.segmented)
            .listRowBackground(Color.clear).listRowInsets(EdgeInsets())
            if rows.isEmpty { Text("まだありません").foregroundColor(.secondary) }
            ForEach(rows, id: \.runID) { run in
                NavigationLink {
                    ScrollView {
                        VStack(alignment: .leading, spacing: 14) {
                            if run.picture != nil { StoredPicture(url: model.picture(run.picture)) }
                            Text(run.words).font(.headline)
                            Text("\(Self.clock.string(from: Date(timeIntervalSince1970: run.at)))　リスタート \(run.restarts)回・移動 \(run.moves)歩")
                                .font(.subheadline).foregroundColor(.secondary)
                            Text("記録の番号 \(run.runID.prefix(8))").font(.footnote).foregroundColor(.secondary)
                        }
                        .padding(16).frame(maxWidth: .infinity, alignment: .leading)
                    }
                    .navigationTitle("記録").navigationBarTitleDisplayMode(.inline)
                } label: {
                    HStack(spacing: 12) {
                        if run.picture != nil {
                            StoredPicture(url: model.picture(run.picture), side: 300).frame(width: 96)
                                .clipShape(RoundedRectangle(cornerRadius: 6, style: .continuous)).accessibilityHidden(true)
                        }
                        VStack(alignment: .leading, spacing: 3) {
                            Text(run.words).font(.subheadline.weight(.semibold))
                                .foregroundColor(run.kind == .target ? found : (run.kind == .confirmed || run.kind == .ended ? .primary : .orange))
                            Text(Self.clock.string(from: Date(timeIntervalSince1970: run.at))).font(.caption).foregroundColor(.secondary)
                        }
                    }
                }
            }
        }
        .navigationTitle("結果の一覧").navigationBarTitleDisplayMode(.inline)
        .onAppear { model.reloadRuns() }
    }
}

private struct NG2LoopShareSheet: UIViewControllerRepresentable {
    let files: [URL]
    let done: (Bool) -> Void
    func makeUIViewController(context: Context) -> UIActivityViewController {
        let sheet = UIActivityViewController(activityItems: files, applicationActivities: nil)
        sheet.completionWithItemsHandler = { _, completed, _, _ in done(completed) }
        return sheet
    }
    func updateUIViewController(_ sheet: UIActivityViewController, context: Context) {}
}
